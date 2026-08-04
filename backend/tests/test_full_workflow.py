import os
import pytest
from app.services.pdf_service import extract_text_from_pdf, PDFExtractionError
from app.services.pdf_generator import generate_resume_pdf, generate_cover_letter_pdf
from app.services.tailoring_service import tailor_resume, generate_cover_letter


def test_pdf_generation_resume(tmp_path):
    output_pdf = os.path.join(tmp_path, "test_resume.pdf")
    generate_resume_pdf(
        candidate_name="Jane Doe",
        candidate_email="jane@example.com",
        title="Senior Cloud Engineer",
        company="Acme Corp",
        summary="Experienced Cloud Engineer with Kubernetes expertise.",
        skills_order="Kubernetes, Terraform, Python, AWS",
        tailored_text="* Developed Kubernetes deployment automation.\n* Optimized AWS cloud infrastructure.",
        output_path=output_pdf,
    )
    assert os.path.exists(output_pdf)
    assert os.path.getsize(output_pdf) > 0


def test_pdf_generation_cover_letter(tmp_path):
    output_pdf = os.path.join(tmp_path, "test_cl.pdf")
    generate_cover_letter_pdf(
        candidate_name="Jane Doe",
        candidate_email="jane@example.com",
        company="Acme Corp",
        job_title="Senior Cloud Engineer",
        cover_letter_text="Dear Hiring Team at Acme Corp,\n\nI am excited to apply for the Senior Cloud Engineer position.\n\nSincerely,\nJane Doe",
        output_path=output_pdf,
    )
    assert os.path.exists(output_pdf)
    assert os.path.getsize(output_pdf) > 0


def test_tailoring_service_fallback():
    result = tailor_resume(
        base_resume_text="Experienced DevOps Engineer with Docker, Kubernetes, and CI/CD background.",
        job_title="DevOps Lead",
        company="TechCorp",
        job_description="Looking for DevOps Lead to manage Kubernetes clusters and Terraform IaC.",
    )
    assert result.summary != ""
    assert result.tailored_resume_text != ""
    assert result.cover_letter_text != ""
    assert result.ai_version != ""
