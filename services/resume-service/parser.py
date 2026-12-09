import io
import re
from typing import Dict, Any, List
from fastapi import HTTPException, status
import pdfplumber
import docx


def validate_magic_bytes(file_bytes: bytes, filename: str) -> str:
    """
    FR-RES-1: Upload PDF or DOCX up to 5 MB.
    Validate extension, MIME type and magic bytes. Reject everything else with a clear message.
    """
    max_size = 5 * 1024 * 1024  # 5 MB
    if len(file_bytes) > max_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of 5 MB (received {len(file_bytes) / (1024 * 1024):.2f} MB).",
        )

    fn = filename.lower()
    if fn.endswith(".pdf"):
        # PDF magic bytes: %PDF
        if not file_bytes.startswith(b"%PDF"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid file signature: Selected file extension is .pdf, but file content does not match the PDF magic header.",
            )
        return "pdf"
    elif fn.endswith(".docx"):
        # DOCX is a zip archive, magic bytes PK\x03\x04
        if not file_bytes.startswith(b"PK\x03\x04"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid file signature: Selected file extension is .docx, but file content does not match the DOCX magic header.",
            )
        return "docx"
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file extension. Only text-based PDF (.pdf) and Microsoft Word (.docx) files are supported.",
        )


def extract_text_from_bytes(file_bytes: bytes, file_type: str) -> str:
    """
    FR-RES-2: Extract text with pdfplumber and python-docx.
    If fewer than 200 characters are extracted, report that the file looks scanned or unsupported.
    """
    raw_text = ""
    try:
        if file_type == "pdf":
            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                pages_text = [page.extract_text() or "" for page in pdf.pages]
                raw_text = "\n".join(pages_text).strip()
        elif file_type == "docx":
            doc = docx.Document(io.BytesIO(file_bytes))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            paragraphs.append(cell.text.strip())
            raw_text = "\n".join(paragraphs).strip()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Could not parse document structure: {str(e)}",
        )

    clean_text = raw_text.strip()
    if len(clean_text) < 200:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Fewer than 200 characters were extracted from this file. "
                "The document appears to be a scanned image or graphic PDF. "
                "Optical Character Recognition (OCR) is out of scope for this MVP. "
                "Please upload a text-based PDF or DOCX file."
            ),
        )

    return clean_text


def parse_resume_sections(text: str) -> Dict[str, Any]:
    """
    FR-RES-3: Parse into structured JSON:
    contact, summary, skills, experience (title, organisation, dates, bullets), education, projects, certifications.
    """
    lines = [line.strip() for line in text.split("\n") if line.strip()]

    # Basic Contact extraction
    email_match = re.search(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b", text)
    phone_match = re.search(r"(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b", text)
    name = lines[0] if lines else "Candidate"
    # Ensure name does not look like an email or header
    if email_match and email_match.group(0) in name:
        name = "Candidate"

    contact = {
        "name": name,
        "email": email_match.group(0) if email_match else "",
        "phone": phone_match.group(0) if phone_match else "",
        "location": "",
    }

    # Section segmentation heuristics
    current_section = "summary"
    sections: Dict[str, List[str]] = {
        "summary": [],
        "skills": [],
        "experience": [],
        "education": [],
        "projects": [],
        "certifications": [],
    }

    section_keywords = {
        "skills": ["skills", "technical skills", "technologies", "core competencies"],
        "experience": [
            "experience",
            "employment history",
            "work experience",
            "professional experience",
        ],
        "education": [
            "education",
            "academic background",
            "qualifications",
            "university",
            "degrees",
        ],
        "projects": ["projects", "personal projects", "key projects", "open source"],
        "certifications": ["certifications", "licenses", "certificates", "courses"],
        "summary": ["summary", "professional summary", "about me", "profile"],
    }

    for line in lines[1:]:
        line_clean = line.strip().lower()
        matched_section = None
        for sec, kws in section_keywords.items():
            if any(line_clean == kw or line_clean.startswith(kw + ":") for kw in kws):
                matched_section = sec
                break
        if matched_section:
            current_section = matched_section
            continue

        sections[current_section].append(line)

    # Format Experience
    exp_bullets = []
    current_role = None
    for exp_line in sections["experience"]:
        # If looks like a bullet
        if exp_line.startswith(("-", "•", "*", "–")) or (current_role and len(exp_line) > 30):
            clean_b = re.sub(r"^[-•*–\s]+", "", exp_line).strip()
            if current_role:
                current_role["bullets"].append(clean_b)
            else:
                exp_bullets.append(clean_b)
        else:
            # New role entry
            current_role = {
                "title": exp_line,
                "organisation": "",
                "dates": "",
                "bullets": [],
            }
            exp_bullets.append(current_role)

    # If experience had simple bullets
    clean_exp_list = []
    for item in exp_bullets:
        if isinstance(item, dict):
            clean_exp_list.append(item)
        elif isinstance(item, str):
            clean_exp_list.append(
                {
                    "title": "Software Engineer",
                    "organisation": "Previous Organisation",
                    "dates": "Recent",
                    "bullets": [item],
                }
            )

    if not clean_exp_list and sections["experience"]:
        clean_exp_list = [
            {
                "title": "Experience",
                "organisation": "",
                "dates": "",
                "bullets": [line for line in sections["experience"] if len(line) > 15],
            }
        ]

    # Skills extraction: explicit skills section first, otherwise extract from full text via taxonomy
    skills_text = " ".join(sections["skills"])
    raw_skill_tokens = [s.strip() for s in re.split(r"[,|;•\n]", skills_text) if s.strip()]
    if not raw_skill_tokens:
        try:
            try:
                from .matcher import taxonomy
            except ImportError:
                from matcher import taxonomy
            raw_skill_tokens = taxonomy.extract_from_text(text)
        except Exception:
            raw_skill_tokens = []

    return {
        "contact": contact,
        "summary": " ".join(sections["summary"][:5]),
        "skills": list(dict.fromkeys(raw_skill_tokens)),
        "experience": clean_exp_list,
        "education": [{"degree": edu, "institution": "", "year": ""} for edu in sections["education"][:3]]
        if sections["education"]
        else [],
        "projects": [{"name": p[:50], "description": p} for p in sections["projects"][:4]]
        if sections["projects"]
        else [],
        "certifications": sections["certifications"],
    }
