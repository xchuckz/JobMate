from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import JobRecord, User
from ..routers.auth import get_current_user

router = APIRouter(prefix="/jobs", tags=["Background Jobs"])


@router.get("/{job_id}")
def get_job_status(job_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    FR-JOB-1: Resume parsing, analysis, export and summary generation run in Celery workers.
    The API returns a job id and the client polls GET /jobs/{id}.
    States: queued, running, succeeded, failed (with error message).
    """
    job = db.query(JobRecord).filter(JobRecord.id == job_id, JobRecord.user_id == user.id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    return {
        "id": job.id,
        "type": job.type,
        "status": job.status,
        "result": job.result,
        "error": job.error,
        "attempts": job.attempts,
        "created_at": job.created_at,
        "updated_at": job.updated_at,
    }
