import re
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    UploadFile,
    File,
    Form,
    Query,
    Response,
)
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from ..database import get_db
from ..models import Resume, JobDescription, Analysis, TailoredResume, User
from ..schemas import (
    ResumeResponse,
    JDResponse,
    JDCreateRequest,
    AnalysisResponse,
    AnalysisCreateRequest,
    RewriteRequest,
    RewriteResponse,
)
from ..service_loader import load_service_module
from .auth import get_current_user

_parser_mod = load_service_module("resume-service", "parser")
_matcher_mod = load_service_module("resume-service", "matcher")
_rewriter_mod = load_service_module("resume-service", "rewriter")
_exporter_mod = load_service_module("resume-service", "exporter")

validate_magic_bytes = _parser_mod.validate_magic_bytes
extract_text_from_bytes = _parser_mod.extract_text_from_bytes
parse_resume_sections = _parser_mod.parse_resume_sections
calculate_match_score = _matcher_mod.calculate_match_score
taxonomy = _matcher_mod.taxonomy
suggest_bullet_rewrites = _rewriter_mod.suggest_bullet_rewrites
generate_tailored_cover_letter = _rewriter_mod.generate_tailored_cover_letter
export_resume_to_docx = _exporter_mod.export_resume_to_docx
export_resume_to_html = _exporter_mod.export_resume_to_html
export_resume_to_pdf = _exporter_mod.export_resume_to_pdf

router = APIRouter(tags=["Resumes & Analysis"])


# --- Resumes (FR-RES-1, 2, 3, 4) ---
@router.post("/resumes", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    label: str = Form("My Resume"),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    FR-RES-1, 2, 3, 4:
    Upload PDF/DOCX (up to 5 MB), validate extension & magic bytes, extract text with pdfplumber/python-docx.
    Each user may keep up to 10 resume versions.
    """
    # Check limit of 10 resume versions
    existing_count = db.query(Resume).filter(Resume.user_id == user.id).count()
    if existing_count >= 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum limit of 10 resume versions reached. Please delete an older resume before uploading a new one.",
        )

    file_bytes = await file.read()
    file_type = validate_magic_bytes(file_bytes, file.filename or "resume.pdf")
    raw_text = extract_text_from_bytes(file_bytes, file_type)
    parsed_data = parse_resume_sections(raw_text)

    resume = Resume(
        user_id=user.id,
        label=label,
        file_blob=file.filename,
        raw_text=raw_text,
        parsed=parsed_data,
        version=existing_count + 1,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    return ResumeResponse.model_validate(resume)


@router.get("/resumes", response_model=List[ResumeResponse])
def list_resumes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    resumes = db.query(Resume).filter(Resume.user_id == user.id).order_by(Resume.created_at.desc()).all()
    return [ResumeResponse.model_validate(r) for r in resumes]


@router.get("/resumes/{resume_id}", response_model=ResumeResponse)
def get_resume(
    resume_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return ResumeResponse.model_validate(resume)


@router.patch("/resumes/{resume_id}", response_model=ResumeResponse)
def update_resume(
    resume_id: str,
    parsed_update: Dict[str, Any],
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-RES-4: Users shall review and edit parsed fields before saving."""
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    resume.parsed = parsed_update
    db.commit()
    db.refresh(resume)
    return ResumeResponse.model_validate(resume)


@router.delete("/resumes/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(
    resume_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    db.delete(resume)
    db.commit()
    return None


# --- Job Descriptions (FR-RES-5, 6) ---
@router.post("/jds", response_model=JDResponse, status_code=status.HTTP_201_CREATED)
def create_jd(
    req: JDCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    FR-RES-5: Accept a JD as pasted text (up to 15,000 characters) with company and role title.
    Optional URL is stored but never fetched.
    """
    clean_text = req.raw_text.strip()

    # Separate required vs preferred sections cleanly when JD labels them
    pref_split = re.split(
        r"\b(?:preferred|nice to have|bonus|optional|plus)\b",
        clean_text,
        maxsplit=1,
        flags=re.IGNORECASE,
    )
    req_skills = taxonomy.extract_from_text(pref_split[0])
    pref_skills = []
    if len(pref_split) > 1:
        pref_skills = [s for s in taxonomy.extract_from_text(pref_split[1]) if s not in req_skills]

    if not req_skills:
        req_skills = taxonomy.extract_from_text(clean_text)

    seniority = (
        "Senior"
        if any(k in clean_text.lower() for k in ("senior", "staff", "principal", "lead"))
        else ("Junior" if any(k in clean_text.lower() for k in ("junior", "entry level", "intern")) else "Mid-Level")
    )

    parsed = {
        "company": req.company,
        "title": req.title,
        "required_skills": req_skills[:12],
        "preferred_skills": pref_skills[:8],
        "seniority": seniority,
    }

    jd = JobDescription(
        user_id=user.id,
        company=req.company,
        title=req.title,
        raw_text=clean_text,
        parsed=parsed,
        url=req.url,
    )
    db.add(jd)
    db.commit()
    db.refresh(jd)
    return JDResponse.model_validate(jd)


@router.get("/jds", response_model=List[JDResponse])
def list_jds(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    jds = (
        db.query(JobDescription)
        .filter(JobDescription.user_id == user.id)
        .order_by(JobDescription.created_at.desc())
        .all()
    )
    return [JDResponse.model_validate(j) for j in jds]


@router.get("/jds/{jd_id}", response_model=JDResponse)
def get_jd(jd_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    jd = db.query(JobDescription).filter(JobDescription.id == jd_id, JobDescription.user_id == user.id).first()
    if not jd:
        raise HTTPException(status_code=404, detail="Job description not found")
    return JDResponse.model_validate(jd)


@router.delete("/jds/{jd_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_jd(jd_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    jd = db.query(JobDescription).filter(JobDescription.id == jd_id, JobDescription.user_id == user.id).first()
    if not jd:
        raise HTTPException(status_code=404, detail="Job description not found")
    db.delete(jd)
    db.commit()
    return None


# --- Analyses & Tailoring (FR-RES-7, 9, 10, 11, 12, 13, 14) ---
@router.post("/analyses", response_model=AnalysisResponse, status_code=status.HTTP_201_CREATED)
def create_analysis(
    req: AnalysisCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == req.resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    jd = db.query(JobDescription).filter(JobDescription.id == req.jd_id, JobDescription.user_id == user.id).first()
    if not jd:
        raise HTTPException(status_code=404, detail="Job description not found")

    resume_skills = resume.parsed.get("skills", [])
    jd_req_skills = jd.parsed.get("required_skills", [])
    jd_pref_skills = jd.parsed.get("preferred_skills", [])

    match_result = calculate_match_score(
        resume_skills=resume_skills,
        resume_text=resume.raw_text or "",
        required_jd_skills=jd_req_skills,
        preferred_jd_skills=jd_pref_skills,
        jd_text=jd.raw_text,
    )

    analysis = Analysis(
        resume_id=resume.id,
        jd_id=jd.id,
        score=match_result["score"],
        breakdown=match_result["breakdown"],
        missing_skills=match_result["missing_skills"],
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    return AnalysisResponse.model_validate(analysis)


@router.get("/analyses/{analysis_id}", response_model=AnalysisResponse)
def get_analysis(
    analysis_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(Analysis).join(Analysis.resume).filter(Analysis.id == analysis_id, Resume.user_id == user.id).first()
    )
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return AnalysisResponse.model_validate(analysis)


def _build_export_response(resume_data: Dict[str, Any], prefix: str, fmt: str) -> Response:
    """Shared ATS export helper returning real PDF, DOCX, or HTML bytes (FR-RES-13)."""
    safe_prefix = re.sub(r"[^A-Za-z0-9._-]+", "_", (prefix or "Tailored").strip()) or "Tailored"
    fmt_clean = fmt.lower()
    if fmt_clean == "docx":
        docx_bytes = export_resume_to_docx(resume_data)
        return Response(
            content=docx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f'attachment; filename="{safe_prefix}_Resume.docx"'},
        )
    elif fmt_clean == "html":
        html_str = export_resume_to_html(resume_data)
        return Response(
            content=html_str.encode("utf-8"),
            media_type="text/html",
            headers={"Content-Disposition": f'attachment; filename="{safe_prefix}_Resume.html"'},
        )
    else:
        pdf_bytes = export_resume_to_pdf(resume_data)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{safe_prefix}_Resume.pdf"'},
        )


@router.post("/resumes/{resume_id}/rewrite", response_model=RewriteResponse)
async def rewrite_resume_bullet(
    resume_id: str,
    req: RewriteRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Allow bullet tailoring directly on a resume even before creating a match analysis."""
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    resume_skills = resume.parsed.get("skills", [])
    res = await suggest_bullet_rewrites(
        bullet_text=req.bullet_text,
        job_context=req.job_context or "Software Engineering",
        resume_skills=resume_skills,
    )
    return RewriteResponse(
        original_bullet=res["original_bullet"],
        variants=res["variants"],
        facts_used=res["facts_used"],
    )


@router.post("/resumes/{resume_id}/export")
@router.get("/resumes/{resume_id}/export")
def export_direct_resume(
    resume_id: str,
    format: str = Query("pdf", pattern="^(pdf|docx|html)$"),
    company: str = Query("Tailored"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return _build_export_response(resume.parsed, company or resume.label, format)


@router.post("/analyses/{analysis_id}/rewrite", response_model=RewriteResponse)
async def rewrite_bullet(
    analysis_id: str,
    req: RewriteRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if analysis_id == "temp" and req.resume_id:
        return await rewrite_resume_bullet(req.resume_id, req, user, db)

    analysis = (
        db.query(Analysis).join(Analysis.resume).filter(Analysis.id == analysis_id, Resume.user_id == user.id).first()
    )
    if not analysis:
        if req.resume_id:
            return await rewrite_resume_bullet(req.resume_id, req, user, db)
        raise HTTPException(status_code=404, detail="Analysis not found")

    resume_skills = analysis.resume.parsed.get("skills", [])
    res = await suggest_bullet_rewrites(
        bullet_text=req.bullet_text,
        job_context=req.job_context or f"{analysis.jd.title} at {analysis.jd.company}",
        resume_skills=resume_skills,
    )
    return RewriteResponse(
        original_bullet=res["original_bullet"],
        variants=res["variants"],
        facts_used=res["facts_used"],
    )


@router.post("/analyses/{analysis_id}/cover-letter")
async def generate_cover_letter(
    analysis_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(Analysis).join(Analysis.resume).filter(Analysis.id == analysis_id, Resume.user_id == user.id).first()
    )
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    return await generate_tailored_cover_letter(
        resume_parsed=analysis.resume.parsed,
        company=analysis.jd.company,
        role_title=analysis.jd.title,
        jd_text=analysis.jd.raw_text,
        jd_parsed=analysis.jd.parsed,
        missing_skills=analysis.missing_skills,
    )


@router.post("/analyses/{analysis_id}/tailor")
def save_tailored_resume(
    analysis_id: str,
    content: Dict[str, Any],
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Persist tailored resume content for a specific analysis (used by exports)."""
    analysis = (
        db.query(Analysis).join(Analysis.resume).filter(Analysis.id == analysis_id, Resume.user_id == user.id).first()
    )
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    tailored = db.query(TailoredResume).filter(TailoredResume.analysis_id == analysis_id).first()
    if tailored:
        tailored.content = content
    else:
        tailored = TailoredResume(analysis_id=analysis_id, content=content)
        db.add(tailored)
    db.commit()
    db.refresh(tailored)
    return {"id": tailored.id, "analysis_id": analysis_id, "status": "saved"}


@router.post("/analyses/{analysis_id}/export")
@router.get("/analyses/{analysis_id}/export")
def export_tailored_resume(
    analysis_id: str,
    format: str = Query("pdf", pattern="^(pdf|docx|html)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(Analysis).join(Analysis.resume).filter(Analysis.id == analysis_id, Resume.user_id == user.id).first()
    )
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    tailored = db.query(TailoredResume).filter(TailoredResume.analysis_id == analysis_id).first()
    resume_content = tailored.content if (tailored and tailored.content) else analysis.resume.parsed
    return _build_export_response(resume_content, analysis.jd.company, format)
