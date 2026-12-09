import datetime
from collections import Counter
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Dict, Any
from ..database import get_db
from ..models import Application, InterviewSession, Analysis, Resume, User
from .auth import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def get_dashboard_summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Dict[str, Any]:
    """FR-DSH-4: Applications by status, sessions completed, practice streak, follow-ups due."""
    apps = db.query(Application).filter(Application.user_id == user.id).all()
    sessions = db.query(InterviewSession).filter(InterviewSession.user_id == user.id).all()

    # Status counts
    status_counts = {
        "wishlist": 0,
        "applied": 0,
        "OA": 0,
        "interview": 0,
        "offer": 0,
        "rejected": 0,
        "withdrawn": 0,
    }
    now = datetime.datetime.now(datetime.timezone.utc)
    followups_due = []

    for a in apps:
        if a.status in status_counts:
            status_counts[a.status] += 1
        if a.followup_on:
            f_time = (
                a.followup_on.replace(tzinfo=datetime.timezone.utc) if a.followup_on.tzinfo is None else a.followup_on
            )
            if f_time <= now + datetime.timedelta(days=1):
                followups_due.append(
                    {
                        "id": a.id,
                        "company": a.company,
                        "role": a.role,
                        "status": a.status,
                        "followup_on": a.followup_on.isoformat(),
                    }
                )

    completed_sessions = [s for s in sessions if s.status == "completed"]

    # Calculate practice streak in days
    session_dates = set()
    for s in completed_sessions:
        if s.created_at:
            session_dates.add(s.created_at.date())

    streak = 0
    check_date = datetime.date.today()
    while check_date in session_dates:
        streak += 1
        check_date -= datetime.timedelta(days=1)

    return {
        "applications_by_status": status_counts,
        "total_applications": len(apps),
        "sessions_completed": len(completed_sessions),
        "practice_streak_days": streak,
        "followups_due": followups_due,
    }


@router.get("/trends")
def get_dashboard_trends(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    FR-DSH-1: Match score trend per application.
    FR-DSH-2: Interview score trend over time with per-dimension bars.
    FR-DSH-3: Weakest topics ranked from the last 10 sessions.
    """
    # 1. Match score trend
    analyses = (
        db.query(Analysis)
        .join(Analysis.resume)
        .filter(Resume.user_id == user.id)
        .order_by(Analysis.created_at.asc())
        .limit(20)
        .all()
    )
    match_trends = [
        {
            "id": a.id,
            "score": round(a.score, 1),
            "date": a.created_at.strftime("%b %d") if a.created_at else "",
            "company": a.jd.company if a.jd else "General",
        }
        for a in analyses
    ]

    # 2. Interview score trends & per-dimension averages
    sessions = (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == user.id, InterviewSession.status == "completed")
        .order_by(InterviewSession.created_at.asc())
        .limit(15)
        .all()
    )

    interview_trends = []
    gaps_counter = Counter()

    for s in sessions:
        summary = s.summary or {}
        dim_avgs = summary.get("dimension_averages", {})
        interview_trends.append(
            {
                "session_id": s.id,
                "date": s.created_at.strftime("%b %d") if s.created_at else "",
                "mode": s.mode,
                "overall_score": round(s.overall_score or 0.0, 1),
                "dimensions": {
                    "relevance": dim_avgs.get("relevance", 0.0),
                    "correctness_or_star": dim_avgs.get("correctness_or_star", 0.0),
                    "depth": dim_avgs.get("depth", 0.0),
                    "clarity": dim_avgs.get("clarity", 0.0),
                },
            }
        )

    # 3. Weakest topics from last 10 sessions (empty until sessions are completed)
    recent_sessions = sessions[-10:] if len(sessions) > 10 else sessions
    for s in recent_sessions:
        summary = s.summary or {}
        for gap in summary.get("top_gaps", []):
            gaps_counter[gap] += 1
        for rec in summary.get("recommended_topics", []):
            gaps_counter[rec] += 1

    weakest_topics = [{"topic": topic, "frequency": count} for topic, count in gaps_counter.most_common(5)]

    return {
        "match_score_trends": match_trends,
        "interview_trends": interview_trends,
        "weakest_topics": weakest_topics,
    }
