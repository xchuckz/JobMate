import datetime
import os
import sys
import logging
from typing import Dict

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from services.api.database import SessionLocal
from services.api.models import (
    JobRecord,
    Resume,
    JobDescription,
    Analysis,
    InterviewSession,
    RefreshToken,
)
from services.worker.celery_app import celery_app

# Resume service logic
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "resume-service")))
try:
    from parser import (
        validate_magic_bytes,
        extract_text_from_bytes,
        parse_resume_sections,
    )
    from matcher import calculate_match_score
except ImportError:
    pass

# Interview service logic
sys.path.insert(
    0,
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "interview-service")),
)
try:
    from summary import compute_session_summary
except ImportError:
    pass

logger = logging.getLogger("worker_tasks")


def update_job_status(db, job_id: str, status: str, result: Dict = None, error: str = None):
    job = db.query(JobRecord).filter(JobRecord.id == job_id).first()
    if job:
        job.status = status
        job.attempts += 1
        if result is not None:
            job.result = result
        if error is not None:
            job.error = error
        db.commit()


@celery_app.task(bind=True, max_retries=3)
def task_parse_resume(self, job_id: str, file_bytes_hex: str, filename: str, user_id: str):
    """
    FR-JOB-1, FR-JOB-2: Background job to parse resume text.
    Idempotent, up to 3 retries on failure.
    """
    db = SessionLocal()
    try:
        update_job_status(db, job_id, "running")
        file_bytes = bytes.fromhex(file_bytes_hex)
        file_type = validate_magic_bytes(file_bytes, filename)
        raw_text = extract_text_from_bytes(file_bytes, file_type)
        parsed = parse_resume_sections(raw_text)

        # Save resume to database
        resume = Resume(
            user_id=user_id,
            label=filename,
            file_blob=filename,
            raw_text=raw_text,
            parsed=parsed,
        )
        db.add(resume)
        db.commit()
        db.refresh(resume)

        res = {"resume_id": resume.id, "char_count": len(raw_text)}
        update_job_status(db, job_id, "succeeded", result=res)
        return res
    except Exception as exc:
        logger.error(f"Error in task_parse_resume: {exc}")
        db.rollback()
        update_job_status(db, job_id, "failed", error=str(exc))
        try:
            self.retry(exc=exc, countdown=2**self.request.retries)
        except Exception:
            pass
    finally:
        db.close()


@celery_app.task(bind=True, max_retries=3)
def task_analyze_jd(self, job_id: str, resume_id: str, jd_id: str, user_id: str):
    """
    FR-JOB-1, FR-JOB-2: Background job for match scoring.
    """
    db = SessionLocal()
    try:
        update_job_status(db, job_id, "running")
        resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user_id).first()
        jd = db.query(JobDescription).filter(JobDescription.id == jd_id, JobDescription.user_id == user_id).first()

        if not resume or not jd:
            raise ValueError("Resume or Job Description not found")

        match_res = calculate_match_score(
            resume_skills=resume.parsed.get("skills", []),
            resume_text=resume.raw_text or "",
            required_jd_skills=jd.parsed.get("required_skills", []),
            preferred_jd_skills=jd.parsed.get("preferred_skills", []),
            jd_text=jd.raw_text,
        )

        analysis = Analysis(
            resume_id=resume.id,
            jd_id=jd.id,
            score=match_res["score"],
            breakdown=match_res["breakdown"],
            missing_skills=match_res["missing_skills"],
        )
        db.add(analysis)
        db.commit()
        db.refresh(analysis)

        res = {"analysis_id": analysis.id, "score": analysis.score}
        update_job_status(db, job_id, "succeeded", result=res)
        return res
    except Exception as exc:
        db.rollback()
        update_job_status(db, job_id, "failed", error=str(exc))
        try:
            self.retry(exc=exc, countdown=2**self.request.retries)
        except Exception:
            pass
    finally:
        db.close()


@celery_app.task(bind=True, max_retries=3)
def task_generate_summary(self, job_id: str, session_id: str, user_id: str):
    """
    FR-JOB-1, FR-JOB-2: Background job to generate session summary.
    """
    db = SessionLocal()
    try:
        update_job_status(db, job_id, "running")
        session = (
            db.query(InterviewSession)
            .filter(InterviewSession.id == session_id, InterviewSession.user_id == user_id)
            .first()
        )
        if not session:
            raise ValueError("Session not found")

        turns_data = [
            {"question_meta": t.question_meta, "score": t.score, "feedback": t.feedback}
            for t in session.turns
            if t.score
        ]
        summary = compute_session_summary(turns_data)
        session.status = "completed"
        session.summary = summary
        session.overall_score = summary["overall_score"]
        db.commit()

        res = {"session_id": session.id, "overall_score": summary["overall_score"]}
        update_job_status(db, job_id, "succeeded", result=res)
        return res
    except Exception as exc:
        db.rollback()
        update_job_status(db, job_id, "failed", error=str(exc))
        try:
            self.retry(exc=exc, countdown=2**self.request.retries)
        except Exception:
            pass
    finally:
        db.close()


@celery_app.task
def task_cleanup_expired_tokens():
    """
    FR-JOB-3: Scheduled task for expired refresh token purge.
    """
    db = SessionLocal()
    try:
        now = datetime.datetime.now(datetime.timezone.utc)
        deleted = (
            db.query(RefreshToken).filter((RefreshToken.expires_at < now) | (RefreshToken.revoked.is_(True))).delete()
        )
        db.commit()
        return {"purged_tokens_count": deleted}
    finally:
        db.close()
