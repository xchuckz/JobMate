import difflib
import sys
import os
from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Response,
)
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from libs.llm_client import default_llm_client, wrap_user_data

try:
    from .parser import (
        validate_magic_bytes,
        extract_text_from_bytes,
        parse_resume_sections,
    )
    from .matcher import calculate_match_score, taxonomy
    from .rewriter import suggest_bullet_rewrites, generate_tailored_cover_letter
    from .exporter import (
        export_resume_to_docx,
        export_resume_to_html,
        export_resume_to_pdf,
    )
except ImportError:
    from parser import (
        validate_magic_bytes,
        extract_text_from_bytes,
        parse_resume_sections,
    )
    from matcher import calculate_match_score, taxonomy
    from rewriter import suggest_bullet_rewrites, generate_tailored_cover_letter
    from exporter import (
        export_resume_to_docx,
        export_resume_to_html,
        export_resume_to_pdf,
    )

app = FastAPI(
    title="Resume Service",
    description="Resume parsing, job description analysis, match scoring, bullet rewriting, and ATS export",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzePayload(BaseModel):
    resume_skills: List[str]
    resume_text: str
    jd_company: str
    jd_title: str
    jd_text: str = Field(max_length=15000)


class RewritePayload(BaseModel):
    bullet_text: str
    job_context: Optional[str] = None
    resume_skills: Optional[List[str]] = None


class CoverLetterPayload(BaseModel):
    resume_summary: str
    resume_skills: List[str]
    company: str
    role_title: str
    jd_text: str


class ExportPayload(BaseModel):
    resume_data: Dict[str, Any]
    format: str = "pdf"  # pdf or docx


class DiffPayload(BaseModel):
    original_text: str
    tailored_text: str


@app.get("/healthz")
def healthz():
    return {"status": "ok", "service": "resume-service"}


@app.post("/parse")
async def parse_resume_endpoint(file: UploadFile = File(...)):
    """
    FR-RES-1, FR-RES-2, FR-RES-3:
    Upload PDF/DOCX up to 5MB, validate magic bytes, extract text, parse sections.
    """
    contents = await file.read()
    file_type = validate_magic_bytes(contents, file.filename or "resume.pdf")
    raw_text = extract_text_from_bytes(contents, file_type)
    parsed = parse_resume_sections(raw_text)

    return {
        "filename": file.filename,
        "file_type": file_type,
        "char_count": len(raw_text),
        "raw_text": raw_text,
        "parsed": parsed,
    }


@app.post("/analyze")
async def analyze_match_endpoint(payload: AnalyzePayload):
    """
    FR-RES-5, FR-RES-6, FR-RES-7:
    Extract skills from JD and calculate match score using calibrated formula 4.2.1.
    """
    # Skill taxonomy extraction first (FR-RES-6)
    taxonomy_skills = taxonomy.extract_from_text(payload.jd_text)

    # LLM extraction second (FR-RES-6)
    jd_llm_res = await default_llm_client.generate(
        task="jd_parse",
        prompt=(
            "Extract the following fields from the job description:\n"
            f"{wrap_user_data(payload.jd_text, 'JOB_DESCRIPTION')}\n"
            "Identify: required_skills (list of core mandatory skills), "
            "preferred_skills (list of nice-to-have skills), "
            "responsibilities (list of 3 key duties), "
            "seniority (Junior, Mid-Level, Senior, Lead), "
            "keywords (top 15 keywords)."
        ),
    )

    llm_required = jd_llm_res.get("required_skills", [])
    llm_preferred = jd_llm_res.get("preferred_skills", [])

    # Merge taxonomy and LLM skills
    combined_required = list(set([taxonomy.normalize(s) for s in (taxonomy_skills[:6] + llm_required)]))
    combined_preferred = list(set([taxonomy.normalize(s) for s in (taxonomy_skills[6:10] + llm_preferred)]))

    if not combined_required:
        combined_required = ["Problem Solving", "Software Engineering"]

    match_result = calculate_match_score(
        resume_skills=payload.resume_skills,
        resume_text=payload.resume_text,
        required_jd_skills=combined_required,
        preferred_jd_skills=combined_preferred,
        jd_text=payload.jd_text,
    )

    match_result["jd_parsed"] = {
        "company": payload.jd_company,
        "title": payload.jd_title,
        "seniority": jd_llm_res.get("seniority", "Mid-Level"),
        "responsibilities": jd_llm_res.get("responsibilities", []),
        "required_skills": combined_required,
        "preferred_skills": combined_preferred,
    }

    return match_result


@app.post("/rewrite")
async def rewrite_endpoint(payload: RewritePayload):
    """
    FR-RES-9, FR-RES-10:
    Suggest up to 3 rewrites per bullet with truthfulness guard.
    """
    res = await suggest_bullet_rewrites(
        bullet_text=payload.bullet_text,
        job_context=payload.job_context or "",
        resume_skills=payload.resume_skills or [],
    )
    return res


@app.post("/cover-letter")
async def cover_letter_endpoint(payload: CoverLetterPayload):
    """
    FR-RES-12: Draft an honest cover letter of at most 300 words.
    """
    return await generate_tailored_cover_letter(
        resume_parsed={
            "summary": payload.resume_summary,
            "skills": payload.resume_skills,
        },
        company=payload.company,
        role_title=payload.role_title,
        jd_text=payload.jd_text,
    )


@app.post("/export")
def export_endpoint(payload: ExportPayload):
    """
    FR-RES-13: Export tailored resume as PDF, DOCX, or HTML using ATS-friendly layout.
    """
    fmt = payload.format.lower()
    if fmt == "docx":
        docx_bytes = export_resume_to_docx(payload.resume_data)
        return Response(
            content=docx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": "attachment; filename=Tailored_Resume.docx"},
        )
    elif fmt == "html":
        html_str = export_resume_to_html(payload.resume_data)
        return Response(
            content=html_str.encode("utf-8"),
            media_type="text/html",
            headers={"Content-Disposition": "attachment; filename=Tailored_Resume.html"},
        )
    else:
        pdf_bytes = export_resume_to_pdf(payload.resume_data)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=Tailored_Resume.pdf"},
        )


@app.post("/diff")
def diff_endpoint(payload: DiffPayload):
    """
    FR-RES-14: Side-by-side diff of original and tailored text.
    """
    orig_lines = payload.original_text.splitlines()
    tailor_lines = payload.tailored_text.splitlines()
    matcher = difflib.SequenceMatcher(None, orig_lines, tailor_lines)

    diff_blocks = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        diff_blocks.append(
            {
                "tag": tag,  # equal, replace, delete, insert
                "original": "\n".join(orig_lines[i1:i2]),
                "tailored": "\n".join(tailor_lines[j1:j2]),
            }
        )

    return {"ratio": round(matcher.ratio(), 3), "blocks": diff_blocks}
