import os
import logging
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

logger = logging.getLogger(__name__)


def ensure_storage_dir(directory: str):
    os.makedirs(directory, exist_ok=True)


def generate_resume_pdf(
    candidate_name: str,
    candidate_email: str,
    title: str,
    company: str,
    summary: str,
    skills_order: str,
    tailored_text: str,
    output_path: str,
) -> str:
    """Generate a clean, professional, ATS-friendly PDF tailored resume using ReportLab."""
    ensure_storage_dir(os.path.dirname(output_path))

    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
    )

    styles = getSampleStyleSheet()

    name_style = ParagraphStyle(
        "CandidateName",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#0f172a"),
        alignment=0,
    )

    meta_style = ParagraphStyle(
        "CandidateMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#475569"),
    )

    section_heading = ParagraphStyle(
        "SectionHeading",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#0284c7"),
        spaceBefore=10,
        spaceAfter=4,
    )

    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=6,
    )

    bullet_style = ParagraphStyle(
        "BulletCustom",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#334155"),
        leftIndent=15,
        spaceAfter=4,
    )

    story = []

    # Header
    story.append(Paragraph(candidate_name or "Candidate Resume", name_style))
    story.append(Paragraph(f"Email: {candidate_email or 'N/A'} | Tailored Role: {title} at {company}", meta_style))
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e1"), spaceAfter=10))

    # Executive Summary
    if summary:
        story.append(Paragraph("PROFESSIONAL SUMMARY", section_heading))
        story.append(Paragraph(summary, body_style))
        story.append(Spacer(1, 6))

    # Core Competencies / Skills
    if skills_order:
        story.append(Paragraph("CORE SKILLS & TECHNICAL COMPETENCIES", section_heading))
        story.append(Paragraph(skills_order, body_style))
        story.append(Spacer(1, 6))

    # Experience / Tailored Resume Text
    story.append(Paragraph("PROFESSIONAL EXPERIENCE & HIGHLIGHTS", section_heading))

    lines = tailored_text.split("\n")
    for line in lines:
        cleaned = line.strip()
        if not cleaned:
            continue
        if cleaned.startswith("-") or cleaned.startswith("•") or cleaned.startswith("*"):
            bullet_text = cleaned.lstrip("-•* ").strip()
            story.append(Paragraph(f"• {bullet_text}", bullet_style))
        elif cleaned.isupper() and len(cleaned) < 50:
            story.append(Paragraph(cleaned, ParagraphStyle("SubHeader", parent=section_heading, fontSize=11, textColor=colors.HexColor("#334155"))))
        else:
            story.append(Paragraph(cleaned, body_style))

    doc.build(story)
    logger.info(f"Generated tailored resume PDF at {output_path}")
    return output_path


def generate_cover_letter_pdf(
    candidate_name: str,
    candidate_email: str,
    company: str,
    job_title: str,
    cover_letter_text: str,
    output_path: str,
) -> str:
    """Generate a clean, professional PDF cover letter using ReportLab."""
    ensure_storage_dir(os.path.dirname(output_path))

    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=45,
        leftMargin=45,
        topMargin=45,
        bottomMargin=45,
    )

    styles = getSampleStyleSheet()

    header_name = ParagraphStyle(
        "CLName",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#0f172a"),
    )

    header_meta = ParagraphStyle(
        "CLMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#64748b"),
    )

    body_style = ParagraphStyle(
        "CLBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10.5,
        leading=15,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=12,
    )

    story = []

    # Header
    story.append(Paragraph(candidate_name or "Applicant", header_name))
    story.append(Paragraph(f"Email: {candidate_email or 'N/A'}", header_meta))
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e1"), spaceAfter=14))

    # Recipient Info
    story.append(Paragraph(f"<b>To: Hiring Team at {company}</b>", body_style))
    story.append(Paragraph(f"<b>Re: Application for {job_title}</b>", body_style))
    story.append(Spacer(1, 10))

    # Body Paragraphs
    paragraphs = cover_letter_text.split("\n\n")
    for p in paragraphs:
        cleaned = p.strip()
        if cleaned:
            story.append(Paragraph(cleaned.replace("\n", "<br/>"), body_style))

    doc.build(story)
    logger.info(f"Generated cover letter PDF at {output_path}")
    return output_path
