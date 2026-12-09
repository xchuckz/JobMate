import html as html_lib
import io
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from typing import Dict, Any


def export_resume_to_docx(resume_data: Dict[str, Any]) -> bytes:
    """
    FR-RES-13: Export tailored resume as DOCX using a single-column, ATS-friendly template.
    Standard typography, clean hierarchy, no tables or complex text boxes that confuse ATS parsers.
    """
    doc = docx.Document()

    # Page Margins (1 inch)
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    contact = resume_data.get("contact", {})
    name = contact.get("name", "Candidate")
    email = contact.get("email", "")
    phone = contact.get("phone", "")
    location = contact.get("location", "")

    # Header - Name
    h_para = doc.add_paragraph()
    h_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_name = h_para.add_run(name)
    run_name.font.name = "Arial"
    run_name.font.size = Pt(20)
    run_name.bold = True
    run_name.font.color.rgb = RGBColor(30, 41, 59)

    # Sub-header - Contact info
    contact_parts = [p for p in [email, phone, location] if p]
    if contact_parts:
        c_para = doc.add_paragraph()
        c_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_c = c_para.add_run("  •  ".join(contact_parts))
        run_c.font.name = "Arial"
        run_c.font.size = Pt(10)
        run_c.font.color.rgb = RGBColor(100, 116, 139)

    doc.add_paragraph()

    def add_section_header(title: str):
        p = doc.add_paragraph()
        run = p.add_run(title.upper())
        run.bold = True
        run.font.name = "Arial"
        run.font.size = Pt(12)
        run.font.color.rgb = RGBColor(30, 41, 59)
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(2)

    # Summary
    summary = resume_data.get("summary", "")
    if summary:
        add_section_header("Professional Summary")
        p = doc.add_paragraph()
        r = p.add_run(summary)
        r.font.name = "Arial"
        r.font.size = Pt(10)

    # Skills
    skills = resume_data.get("skills", [])
    if skills:
        add_section_header("Technical Skills")
        p = doc.add_paragraph()
        r = p.add_run(", ".join(skills))
        r.font.name = "Arial"
        r.font.size = Pt(10)

    # Experience
    experience = resume_data.get("experience", [])
    if experience:
        add_section_header("Professional Experience")
        for exp in experience:
            title = exp.get("title", "")
            org = exp.get("organisation", "")
            dates = exp.get("dates", "")

            p_title = doc.add_paragraph()
            p_title.paragraph_format.space_before = Pt(4)
            p_title.paragraph_format.space_after = Pt(1)
            r_title = p_title.add_run(f"{title} – {org}")
            r_title.bold = True
            r_title.font.name = "Arial"
            r_title.font.size = Pt(10.5)

            if dates:
                r_dates = p_title.add_run(f"  |  {dates}")
                r_dates.font.name = "Arial"
                r_dates.font.size = Pt(9.5)
                r_dates.font.color.rgb = RGBColor(100, 116, 139)

            for bullet in exp.get("bullets", []):
                bp = doc.add_paragraph(style="List Bullet")
                bp.paragraph_format.space_before = Pt(1)
                bp.paragraph_format.space_after = Pt(1)
                rb = bp.add_run(bullet)
                rb.font.name = "Arial"
                rb.font.size = Pt(10)

    # Education
    education = resume_data.get("education", [])
    if education:
        add_section_header("Education")
        for edu in education:
            deg = edu.get("degree", "")
            inst = edu.get("institution", "")
            yr = edu.get("year", "")
            p = doc.add_paragraph()
            r = p.add_run(f"{deg} – {inst} ({yr})".strip(" – ()"))
            r.font.name = "Arial"
            r.font.size = Pt(10)

    # Projects
    projects = resume_data.get("projects", [])
    if projects:
        add_section_header("Projects")
        for proj in projects:
            pname = proj.get("name", "")
            pdesc = proj.get("description", "")
            p = doc.add_paragraph(style="List Bullet")
            rb = p.add_run(f"{pname}: {pdesc}" if pname else pdesc)
            rb.font.name = "Arial"
            rb.font.size = Pt(10)

    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


def export_resume_to_html(resume_data: Dict[str, Any]) -> str:
    """
    FR-RES-13: ATS-friendly, single-column HTML template suitable for direct print-to-PDF
    or WeasyPrint rendering.
    """
    contact = resume_data.get("contact", {})
    name = html_lib.escape(contact.get("name", "Candidate"))
    email = html_lib.escape(contact.get("email", ""))
    phone = html_lib.escape(contact.get("phone", ""))
    location = html_lib.escape(contact.get("location", ""))
    summary = html_lib.escape(resume_data.get("summary", ""))
    skills = [html_lib.escape(str(s)) for s in resume_data.get("skills", [])]
    experience = resume_data.get("experience", [])
    education = resume_data.get("education", [])
    projects = resume_data.get("projects", [])

    contact_line = " • ".join([p for p in [email, phone, location] if p])

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{name} - Resume</title>
<style>
  @page {{ margin: 0.75in; size: letter; }}
  body {{
    font-family: Arial, Helvetica, sans-serif;
    color: #1e293b;
    line-height: 1.4;
    font-size: 10pt;
    margin: 0;
    padding: 0;
  }}
  .header {{ text-align: center; margin-bottom: 16px; border-bottom: 1px solid #cbd5e1; padding-bottom: 8px; }}
  .name {{ font-size: 20pt; font-weight: bold; margin: 0; color: #0f172a; }}
  .contact {{ font-size: 9.5pt; color: #64748b; margin-top: 4px; }}
  .section {{ margin-top: 14px; margin-bottom: 8px; }}
  .section-title {{
    font-size: 11pt;
    font-weight: bold;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    border-bottom: 1px solid #94a3b8;
    padding-bottom: 2px;
    margin-bottom: 6px;
    color: #0f172a;
  }}
  .role-header {{ font-weight: bold; font-size: 10.5pt; margin-top: 6px; margin-bottom: 2px; display: flex; justify-content: space-between; }}
  .dates {{ font-style: italic; font-weight: normal; color: #64748b; }}
  ul {{ margin: 3px 0 6px 18px; padding: 0; }}
  li {{ margin-bottom: 2px; }}
</style>
</head>
<body>
  <div class="header">
    <div class="name">{name}</div>
    <div class="contact">{contact_line}</div>
  </div>
"""
    if summary:
        html += f"""
  <div class="section">
    <div class="section-title">Professional Summary</div>
    <p style="margin: 0;">{summary}</p>
  </div>
"""
    if skills:
        html += f"""
  <div class="section">
    <div class="section-title">Technical Skills</div>
    <p style="margin: 0;">{", ".join(skills)}</p>
  </div>
"""
    if experience:
        html += """
  <div class="section">
    <div class="section-title">Professional Experience</div>
"""
        for exp in experience:
            title = html_lib.escape(exp.get("title", ""))
            org = html_lib.escape(exp.get("organisation", ""))
            dates = html_lib.escape(exp.get("dates", ""))
            bullets = exp.get("bullets", [])
            html += f"""
    <div class="role-header">
      <span>{title}{f" – {org}" if org else ""}</span>
      <span class="dates">{dates}</span>
    </div>
    <ul>
"""
            for b in bullets:
                html += f"      <li>{html_lib.escape(str(b))}</li>\n"
            html += "    </ul>\n"
        html += "  </div>\n"

    if education:
        html += """
  <div class="section">
    <div class="section-title">Education</div>
"""
        for edu in education:
            deg = html_lib.escape(edu.get("degree", ""))
            inst = html_lib.escape(edu.get("institution", ""))
            yr = html_lib.escape(edu.get("year", ""))
            inst_part = f" – {inst}" if inst else ""
            yr_part = f" ({yr})" if yr else ""
            html += f"    <div><strong>{deg}</strong>{inst_part}{yr_part}</div>\n"
        html += "  </div>\n"

    if projects:
        html += """
  <div class="section">
    <div class="section-title">Key Projects</div>
    <ul>
"""
        for p in projects:
            pname = html_lib.escape(p.get("name", ""))
            pdesc = html_lib.escape(p.get("description", ""))
            html += f"      <li><strong>{pname}:</strong> {pdesc}</li>\n"
        html += "    </ul>\n  </div>\n"

    html += "</body>\n</html>"
    return html


def export_resume_to_pdf(resume_data: Dict[str, Any]) -> bytes:
    """
    FR-RES-13: Export tailored resume as PDF using a single-column, ATS-friendly template.
    Uses WeasyPrint primarily, falling back to pure-Python ReportLab if native Pango
    system libraries are absent (e.g. local Windows dev without GTK).
    """
    html_str = export_resume_to_html(resume_data)
    try:
        from weasyprint import HTML

        return HTML(string=html_str).write_pdf()
    except Exception:
        pass

    # Pure-Python ATS-friendly single-column PDF fallback via ReportLab
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, HRFlowable
    from reportlab.lib.enums import TA_CENTER

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()
    name_style = ParagraphStyle(
        "ResumeName",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=4,
    )
    contact_style = ParagraphStyle(
        "ResumeContact",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=12,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#64748b"),
        spaceAfter=10,
    )
    section_style = ParagraphStyle(
        "ResumeSection",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=10,
        spaceAfter=4,
    )
    role_style = ParagraphStyle(
        "ResumeRole",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        leading=13,
        textColor=colors.HexColor("#1e293b"),
        spaceBefore=6,
        spaceAfter=2,
    )
    body_style = ParagraphStyle(
        "ResumeBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=13.5,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=3,
    )
    bullet_style = ParagraphStyle(
        "ResumeBullet",
        parent=body_style,
        leftIndent=14,
        firstLineIndent=-10,
        spaceAfter=2,
    )

    story = []
    contact = resume_data.get("contact", {})
    name = html_lib.escape(contact.get("name", "Candidate"))
    contact_parts = [
        html_lib.escape(p)
        for p in [
            contact.get("email", ""),
            contact.get("phone", ""),
            contact.get("location", ""),
        ]
        if p
    ]

    story.append(Paragraph(name, name_style))
    if contact_parts:
        story.append(Paragraph(" • ".join(contact_parts), contact_style))
    story.append(HRFlowable(width="100%", thickness=0.75, color=colors.HexColor("#cbd5e1"), spaceAfter=6))

    summary = resume_data.get("summary", "")
    if summary:
        story.append(Paragraph("PROFESSIONAL SUMMARY", section_style))
        story.append(
            HRFlowable(
                width="100%",
                thickness=0.5,
                color=colors.HexColor("#94a3b8"),
                spaceAfter=4,
            )
        )
        story.append(Paragraph(html_lib.escape(summary), body_style))

    skills = resume_data.get("skills", [])
    if skills:
        story.append(Paragraph("TECHNICAL SKILLS", section_style))
        story.append(
            HRFlowable(
                width="100%",
                thickness=0.5,
                color=colors.HexColor("#94a3b8"),
                spaceAfter=4,
            )
        )
        story.append(Paragraph(html_lib.escape(", ".join(str(s) for s in skills)), body_style))

    experience = resume_data.get("experience", [])
    if experience:
        story.append(Paragraph("PROFESSIONAL EXPERIENCE", section_style))
        story.append(
            HRFlowable(
                width="100%",
                thickness=0.5,
                color=colors.HexColor("#94a3b8"),
                spaceAfter=4,
            )
        )
        for exp in experience:
            title = html_lib.escape(exp.get("title", ""))
            org = html_lib.escape(exp.get("organisation", ""))
            dates = html_lib.escape(exp.get("dates", ""))
            header_txt = f"{title}{f' – {org}' if org else ''}"
            if dates:
                header_txt += f" <font color='#64748b'><i>({dates})</i></font>"
            story.append(Paragraph(header_txt, role_style))
            for b in exp.get("bullets", []):
                story.append(Paragraph(f"• {html_lib.escape(str(b))}", bullet_style))

    education = resume_data.get("education", [])
    if education:
        story.append(Paragraph("EDUCATION", section_style))
        story.append(
            HRFlowable(
                width="100%",
                thickness=0.5,
                color=colors.HexColor("#94a3b8"),
                spaceAfter=4,
            )
        )
        for edu in education:
            deg = html_lib.escape(edu.get("degree", ""))
            inst = html_lib.escape(edu.get("institution", ""))
            yr = html_lib.escape(edu.get("year", ""))
            line = f"<b>{deg}</b>{f' – {inst}' if inst else ''}{f' ({yr})' if yr else ''}"
            story.append(Paragraph(line, body_style))

    projects = resume_data.get("projects", [])
    if projects:
        story.append(Paragraph("KEY PROJECTS", section_style))
        story.append(
            HRFlowable(
                width="100%",
                thickness=0.5,
                color=colors.HexColor("#94a3b8"),
                spaceAfter=4,
            )
        )
        for proj in projects:
            pname = html_lib.escape(proj.get("name", ""))
            pdesc = html_lib.escape(proj.get("description", ""))
            story.append(
                Paragraph(
                    f"• <b>{pname}:</b> {pdesc}" if pname else f"• {pdesc}",
                    bullet_style,
                )
            )

    doc.build(story)
    return buf.getvalue()
