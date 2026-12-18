import json
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional

from ..database import get_db
from ..models import (
    InterviewSession,
    InterviewTurn,
    Resume,
    JobDescription,
    User,
    CompanyQuestion,
    QuestionReport,
)
from ..schemas import InterviewSessionCreate, AnswerSubmitRequest
from ..service_loader import load_service_module
from .auth import get_current_user

_gen_mod = load_service_module("interview-service", "generator")
_scorer_mod = load_service_module("interview-service", "scorer")
_summary_mod = load_service_module("interview-service", "summary")

generate_interview_question = _gen_mod.generate_interview_question
qbank = _gen_mod.qbank
score_candidate_answer = _scorer_mod.score_candidate_answer
compute_session_summary = _summary_mod.compute_session_summary

router = APIRouter(prefix="/interviews", tags=["Interview Room"])


def _load_db_company_questions(db: Session, user_id: str, company: Optional[str] = None) -> List[Dict[str, Any]]:
    """Fetch approved community/curated company questions plus this user's own reports via SQL."""
    user_pending_ids = [
        r.question_id
        for r in db.query(QuestionReport.question_id).filter(QuestionReport.submitted_by == user_id).all()
        if r.question_id
    ]
    query = db.query(CompanyQuestion)
    if user_pending_ids:
        query = query.filter(or_(CompanyQuestion.status == "approved", CompanyQuestion.id.in_(user_pending_ids)))
    else:
        query = query.filter(CompanyQuestion.status == "approved")

    if company:
        norm_c = qbank.normalize_company(company)
        query = query.filter(CompanyQuestion.company_name.ilike(f"%{norm_c}%"))

    rows = query.order_by(CompanyQuestion.report_count.desc(), CompanyQuestion.year_reported.desc()).limit(50).all()
    return [
        {
            "id": cq.id,
            "company": cq.company_name,
            "role": cq.role_name,
            "round_type": cq.round_type,
            "topic": cq.topic,
            "difficulty": cq.difficulty,
            "text": cq.text,
            "year_reported": cq.year_reported,
            "report_count": cq.report_count,
            "provenance_label": (
                f"Reported by {cq.report_count} candidates ({cq.year_reported})"
                if cq.source_type != "generated"
                else "Predicted from the job description"
            ),
        }
        for cq in rows
    ]


def _get_recent_user_questions(db: Session, user_id: str, limit: int = 40) -> List[str]:
    """Retrieve recently asked questions across prior sessions to avoid cross-session repeats."""
    recent_turns = (
        db.query(InterviewTurn.question)
        .join(InterviewSession, InterviewTurn.session_id == InterviewSession.id)
        .filter(InterviewSession.user_id == user_id)
        .order_by(InterviewTurn.created_at.desc())
        .limit(limit)
        .all()
    )
    return [row[0] for row in recent_turns if row[0]]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_interview_session(
    req: InterviewSessionCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    FR-INT-1, FR-INT-2: Start interview session, generate question 1.
    """
    # Fetch resume data if linked
    resume_data = None
    if req.resume_id:
        r = db.query(Resume).filter(Resume.id == req.resume_id, Resume.user_id == user.id).first()
        if r:
            resume_data = r.parsed

    # Fetch JD text if linked
    jd_text = None
    if req.jd_id:
        j = db.query(JobDescription).filter(JobDescription.id == req.jd_id, JobDescription.user_id == user.id).first()
        if j:
            jd_text = j.raw_text
            if not req.company:
                req.company = j.company
            if not req.role:
                req.role = j.title

    db_company_qs = _load_db_company_questions(db, user.id, req.company)
    prior_asked = _get_recent_user_questions(db, user.id)

    first_q = await generate_interview_question(
        mode=req.mode,
        difficulty=req.difficulty,
        question_idx=1,
        total_questions=req.question_count,
        company=req.company,
        role=req.role,
        resume_data=resume_data,
        jd_text=jd_text,
        asked_questions=prior_asked,
        extra_company_questions=db_company_qs,
    )

    session = InterviewSession(
        user_id=user.id,
        application_id=req.application_id,
        company=req.company,
        role=req.role,
        mode=req.mode,
        difficulty=req.difficulty,
        status="in_progress",
        summary={
            "question_count": req.question_count,
            "resume_id": req.resume_id,
            "jd_id": req.jd_id,
        },
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    # First turn
    turn = InterviewTurn(
        session_id=session.id,
        idx=1,
        question=first_q["text"],
        question_meta=first_q,
        answer=None,
        score={},
        feedback={},
    )
    db.add(turn)
    db.commit()
    db.refresh(turn)

    return {
        "id": session.id,
        "company": session.company,
        "role": session.role,
        "mode": session.mode,
        "difficulty": session.difficulty,
        "status": session.status,
        "question_count": req.question_count,
        "current_turn": {
            "id": turn.id,
            "idx": turn.idx,
            "question": turn.question,
            "question_meta": turn.question_meta,
        },
    }


@router.get("")
def list_interview_sessions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """FR-INT-8: List user past sessions."""
    sessions = (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == user.id)
        .order_by(InterviewSession.created_at.desc())
        .all()
    )

    return [
        {
            "id": s.id,
            "company": s.company,
            "role": s.role,
            "mode": s.mode,
            "difficulty": s.difficulty,
            "status": s.status,
            "overall_score": s.overall_score,
            "turn_count": len(s.turns),
            "created_at": s.created_at,
        }
        for s in sessions
    ]


@router.get("/{session_id}")
def get_interview_session(
    session_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-INT-8: Review past transcripts and summary."""
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found")

    return {
        "id": session.id,
        "company": session.company,
        "role": session.role,
        "mode": session.mode,
        "difficulty": session.difficulty,
        "status": session.status,
        "overall_score": session.overall_score,
        "summary": session.summary,
        "created_at": session.created_at,
        "turns": [
            {
                "id": t.id,
                "idx": t.idx,
                "question": t.question,
                "question_meta": t.question_meta,
                "answer": t.answer,
                "score": t.score,
                "feedback": t.feedback,
            }
            for t in session.turns
        ],
    }


@router.post("/{session_id}/answer")
async def submit_answer(
    session_id: str,
    req: AnswerSubmitRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    FR-INT-4, FR-INT-5, FR-INT-6:
    Submit candidate answer (up to 3000 chars), score it 0-5, and return feedback + follow-up or next question.
    """
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found")

    if session.status != "in_progress":
        raise HTTPException(status_code=400, detail="This session has already ended.")

    # Find the current pending turn
    unanswered_turns = [t for t in session.turns if t.answer is None]
    if not unanswered_turns:
        raise HTTPException(status_code=400, detail="No pending question to answer.")

    current_turn = unanswered_turns[0]
    is_already_followup = current_turn.question_meta.get("is_followup", False)

    # Score answer
    score_res = await score_candidate_answer(
        question_text=current_turn.question,
        answer_text=req.answer,
        mode=session.mode,
        difficulty=session.difficulty,
        has_prior_followup=is_already_followup,
    )

    current_turn.answer = req.answer
    current_turn.score = score_res["scores"]
    current_turn.feedback = {
        "strengths": score_res["strengths"],
        "improvements": score_res["improvements"],
        "model_answer_outline": score_res["model_answer_outline"],
        "model_answer_disclaimer": score_res["model_answer_disclaimer"],
    }

    db.commit()

    followup = score_res.get("followup_question")
    next_turn = None

    # FR-INT-6: Trigger follow-up if applicable
    if followup and not is_already_followup:
        fu_turn = InterviewTurn(
            session_id=session.id,
            idx=len(session.turns) + 1,
            question=followup,
            question_meta={
                "id": f"q-fu-{len(session.turns) + 1}",
                "topic": current_turn.question_meta.get("topic", "follow-up"),
                "difficulty": session.difficulty,
                "source": "llm",
                "is_followup": True,
                "provenance_label": "Interviewer Follow-Up (Deeper Inquiry)",
            },
            answer=None,
            score={},
            feedback={},
        )
        db.add(fu_turn)
        db.commit()
        db.refresh(fu_turn)
        next_turn = {
            "id": fu_turn.id,
            "idx": fu_turn.idx,
            "question": fu_turn.question,
            "question_meta": fu_turn.question_meta,
        }
    else:
        # Respect configured session question_count (3 to 10) and preserve linked resume/JD context
        meta = session.summary or {}
        target_count = int(meta.get("question_count", 5))
        answered_non_fu = len([t for t in session.turns if not t.question_meta.get("is_followup", False)])
        if answered_non_fu < target_count:
            asked = list(dict.fromkeys([t.question for t in session.turns] + _get_recent_user_questions(db, user.id)))
            resume_data = None
            if meta.get("resume_id"):
                r = db.query(Resume).filter(Resume.id == meta["resume_id"], Resume.user_id == user.id).first()
                if r:
                    resume_data = r.parsed
            jd_text = None
            if meta.get("jd_id"):
                j = (
                    db.query(JobDescription)
                    .filter(
                        JobDescription.id == meta["jd_id"],
                        JobDescription.user_id == user.id,
                    )
                    .first()
                )
                if j:
                    jd_text = j.raw_text
            db_company_qs = _load_db_company_questions(db, user.id, session.company)

            next_q = await generate_interview_question(
                mode=session.mode,
                difficulty=session.difficulty,
                question_idx=answered_non_fu + 1,
                total_questions=target_count,
                company=session.company,
                role=session.role,
                resume_data=resume_data,
                jd_text=jd_text,
                asked_questions=asked,
                extra_company_questions=db_company_qs,
            )
            nq_turn = InterviewTurn(
                session_id=session.id,
                idx=len(session.turns) + 1,
                question=next_q["text"],
                question_meta=next_q,
                answer=None,
                score={},
                feedback={},
            )
            db.add(nq_turn)
            db.commit()
            db.refresh(nq_turn)
            next_turn = {
                "id": nq_turn.id,
                "idx": nq_turn.idx,
                "question": nq_turn.question,
                "question_meta": nq_turn.question_meta,
            }

    return {
        "evaluated_turn": {
            "id": current_turn.id,
            "idx": current_turn.idx,
            "score": current_turn.score,
            "feedback": current_turn.feedback,
        },
        "is_followup": bool(followup),
        "next_turn": next_turn,
        "session_completed": (next_turn is None),
    }


@router.post("/{session_id}/finish")
def finish_interview_session(
    session_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    FR-INT-7: Summary generation and persistence.
    """
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found")

    turns_data = [
        {"question_meta": t.question_meta, "score": t.score, "feedback": t.feedback} for t in session.turns if t.score
    ]

    summary = compute_session_summary(turns_data)
    session.status = "completed"
    session.summary = summary
    session.overall_score = summary["overall_score"]
    db.commit()

    return {
        "session_id": session.id,
        "status": "completed",
        "overall_score": summary["overall_score"],
        "summary": summary,
    }


@router.get("/{session_id}/stream")
async def stream_question(
    session_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    FR-INT-9: Server-Sent Events (SSE) streaming for interviewer output.
    """
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found")

    # Find last question
    target_turn = session.turns[-1] if session.turns else None
    if not target_turn:
        raise HTTPException(status_code=400, detail="No turns in session")

    text = target_turn.question

    async def event_generator():
        # Emit SSE payload immediately without artificial per-word sleep
        payload = json.dumps({"chunk": text, "question_meta": target_turn.question_meta, "done": True})
        yield f"data: {payload}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
