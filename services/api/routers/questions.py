from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional
from ..database import get_db
from ..models import Company, Role, CompanyQuestion, QuestionReport, User
from ..schemas import QuestionReportSubmit
from .auth import get_current_user

router = APIRouter(tags=["Question Intelligence"])


def require_operator(user: User = Depends(get_current_user)) -> User:
    if not user.is_operator:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Operator access required")
    return user


@router.get("/companies")
def search_companies(q: str = Query("", min_length=0), db: Session = Depends(get_db)):
    """Autocomplete company names (FR-CQ-4)."""
    q_lower = q.lower().strip()
    companies = db.query(Company).all()
    results = []
    for c in companies:
        if not q_lower:
            results.append({"id": c.id, "name": c.name, "sector": c.sector})
            continue
        # Check canonical name or aliases
        if q_lower in c.name.lower() or any(q_lower in a.lower() for a in (c.aliases or [])):
            results.append({"id": c.id, "name": c.name, "sector": c.sector})
    return results[:15]


@router.get("/roles")
def search_roles(q: str = Query("", min_length=0), db: Session = Depends(get_db)):
    """Autocomplete role titles (FR-CQ-4)."""
    q_lower = q.lower().strip()
    roles = db.query(Role).all()
    results = []
    for r in roles:
        if not q_lower:
            results.append({"id": r.id, "canonical_title": r.canonical_title, "level": r.level})
            continue
        if q_lower in r.canonical_title.lower() or any(q_lower in a.lower() for a in (r.aliases or [])):
            results.append({"id": r.id, "canonical_title": r.canonical_title, "level": r.level})
    return results[:15]


@router.get("/questions")
def get_interview_questions(
    company: Optional[str] = None,
    role: Optional[str] = None,
    round_type: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    FR-CQ-2: Tiered retrieval order:
    1. Approved questions for the same company and role
    2. Same company, related role
    3. Same sector and role
    4. General role questions
    FR-CQ-3: Provenance labels. Submitters never shown (FR-CQ-8).
    """
    results = []
    comp_norm = company.strip().lower() if company else ""
    role_norm = role.strip().lower() if role else ""

    # Resolve company and role aliases from DB (FR-CQ-4)
    if comp_norm:
        for c in db.query(Company).all():
            if comp_norm == c.name.lower() or any(comp_norm == a.lower() for a in (c.aliases or [])):
                comp_norm = c.name.lower()
                break
    if role_norm:
        for r in db.query(Role).all():
            if role_norm == r.canonical_title.lower() or any(role_norm == a.lower() for a in (r.aliases or [])):
                role_norm = r.canonical_title.lower()
                break

    # Fetch company questions
    query = db.query(CompanyQuestion)
    if round_type and round_type != "all":
        query = query.filter(CompanyQuestion.round_type == round_type)

    all_cq = query.all()
    # Prefetch user's reported question IDs in one query (avoid N+1 loop)
    user_reported_qids = {
        r.question_id for r in db.query(QuestionReport.question_id).filter(QuestionReport.submitted_by == user.id).all()
    }

    tier1 = []
    tier2 = []
    other = []

    for cq in all_cq:
        # Check approved OR submitted by current user (FR-CQ-7)
        if cq.status != "approved" and cq.id not in user_reported_qids:
            continue

        cq_comp = cq.company_name.lower()
        cq_role = cq.role_name.lower()

        item = {
            "id": cq.id,
            "company": cq.company_name,
            "role": cq.role_name,
            "round_type": cq.round_type,
            "topic": cq.topic,
            "difficulty": cq.difficulty,
            "text": cq.text,
            "year_reported": cq.year_reported,
            "report_count": cq.report_count,
            "provenance_label": f"Reported by {cq.report_count} candidates ({cq.year_reported})"
            if cq.source_type != "generated"
            else "Predicted from the job description",
            "source_type": cq.source_type,
            "status": cq.status,
        }

        if (
            comp_norm
            and role_norm
            and (comp_norm in cq_comp or cq_comp in comp_norm)
            and (role_norm in cq_role or cq_role in role_norm)
        ):
            tier1.append(item)
        elif comp_norm and (comp_norm in cq_comp or cq_comp in comp_norm):
            tier2.append(item)
        else:
            other.append(item)

    # Sort tier1 and tier2 by report count & recency (FR-CQ-5)
    tier1.sort(key=lambda x: (x["report_count"], x["year_reported"]), reverse=True)
    tier2.sort(key=lambda x: (x["report_count"], x["year_reported"]), reverse=True)

    results.extend(tier1)
    results.extend(tier2)
    if len(results) < 10:
        results.extend(other[: (10 - len(results))])

    # Coverage summary for UI (FR-CQ-12): report actual company/role match count, never inflated by fallback 'other'
    if comp_norm and role_norm:
        coverage = len(tier1) + len(tier2)
    elif comp_norm:
        coverage = len(tier1) + len(tier2)
    else:
        coverage = len(results)

    return {
        "company": company,
        "role": role,
        "coverage_count": coverage,
        "questions": results,
    }


@router.post("/question-reports", status_code=status.HTTP_201_CREATED)
def submit_question_report(
    req: QuestionReportSubmit,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    FR-CQ-7: Log questions asked from real interviews.
    FR-CQ-9: Submissions are question statements only. Warns about NDAs.
    FR-CQ-6: Deduplicate by similarity or create pending question.
    """
    clean_text = req.question_text.strip()
    if len(clean_text) < 15:
        raise HTTPException(
            status_code=400,
            detail="Question text too short. Please provide a clear question statement.",
        )

    # Deduplicate against existing questions for this company (FR-CQ-6)
    existing = (
        db.query(CompanyQuestion)
        .filter(
            CompanyQuestion.company_name.ilike(req.company_name.strip()),
            CompanyQuestion.role_name.ilike(req.role_name.strip()),
        )
        .all()
    )

    target_cq = None
    for item in existing:
        # Check text overlap / similarity
        words_new = set(clean_text.lower().split())
        words_old = set(item.text.lower().split())
        intersection = words_new.intersection(words_old)
        union = words_new.union(words_old)
        similarity = len(intersection) / len(union) if union else 0.0

        if similarity > 0.70 or clean_text.lower() in item.text.lower():
            target_cq = item
            item.report_count += 1
            break

    if not target_cq:
        target_cq = CompanyQuestion(
            company_name=req.company_name.strip(),
            role_name=req.role_name.strip(),
            round_type=req.round_type,
            topic="technical" if req.round_type == "technical" else "behavioural",
            difficulty="medium",
            text=clean_text,
            source_type="user_reported",
            report_count=1,
            status="pending",  # Needs operator approval for general visibility (FR-CQ-7)
        )
        db.add(target_cq)
        db.commit()
        db.refresh(target_cq)

    # Record report anonymously (submitted_by stored for ownership, never exposed in public UI)
    report = QuestionReport(
        question_id=target_cq.id,
        company_name=req.company_name.strip(),
        role_name=req.role_name.strip(),
        round_type=req.round_type,
        question_text=clean_text,
        submitted_by=user.id,
        status="pending",
    )
    db.add(report)
    db.commit()

    return {
        "message": "Interview question logged successfully. It is available to you immediately and will be visible to other candidates after operator moderation.",
        "question_id": target_cq.id,
        "status": "pending",
    }


@router.get("/question-reports/mine")
def get_my_question_reports(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    reports = (
        db.query(QuestionReport)
        .filter(QuestionReport.submitted_by == user.id)
        .order_by(QuestionReport.reported_on.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "company_name": r.company_name,
            "role_name": r.role_name,
            "round_type": r.round_type,
            "question_text": r.question_text,
            "status": r.status,
            "reported_on": r.reported_on,
        }
        for r in reports
    ]


# Operator Moderation Queue (FR-CQ-7)
@router.get("/admin/question-reports")
def list_pending_reports(operator: User = Depends(require_operator), db: Session = Depends(get_db)):
    reports = db.query(QuestionReport).filter(QuestionReport.status == "pending").all()
    return [
        {
            "id": r.id,
            "question_id": r.question_id,
            "company_name": r.company_name,
            "role_name": r.role_name,
            "round_type": r.round_type,
            "question_text": r.question_text,
            "reported_on": r.reported_on,
        }
        for r in reports
    ]


@router.patch("/admin/question-reports/{report_id}")
def moderate_report(
    report_id: str,
    action: str = Query(..., pattern="^(approve|reject)$"),
    operator: User = Depends(require_operator),
    db: Session = Depends(get_db),
):
    report = db.query(QuestionReport).filter(QuestionReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    new_status = "approved" if action == "approve" else "rejected"
    report.status = new_status

    if report.question_id:
        cq = db.query(CompanyQuestion).filter(CompanyQuestion.id == report.question_id).first()
        if cq:
            cq.status = new_status

    db.commit()
    return {"message": f"Report has been {new_status}"}
