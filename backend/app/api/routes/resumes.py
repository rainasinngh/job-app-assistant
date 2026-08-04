import os
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.resume import Resume
from app.repositories.job_repo import JobRepository
from app.repositories.resume_repo import ResumeRepository
from app.schemas.resume import ResumeOut, TailorRequest, TailorFreeformRequest, TailorPreviewRequest
from app.services.tailoring_service import tailor_resume
from app.services.scoring_service import score_resume_against_job
from app.services.pdf_service import extract_text_from_pdf, PDFExtractionError

router = APIRouter(prefix="/api/resumes", tags=["resumes"])


@router.post("/parse-pdf")
async def parse_resume_pdf(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    """Extract plain text from an uploaded resume PDF without immediately saving to profile."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files (.pdf) are supported.")

    contents = await file.read()
    try:
        extracted_text = extract_text_from_pdf(contents)
    except PDFExtractionError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {
        "filename": file.filename,
        "extracted_text": extracted_text,
        "char_count": len(extracted_text),
    }


@router.post("/tailor-preview")
def tailor_preview(
    payload: TailorPreviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generates preview of tailored resume and cover letter without saving to database."""
    if not current_user.base_resume_text:
        raise HTTPException(status_code=400, detail="Please upload or set your base resume first.")

    job_title = payload.job_title or "Position"
    company = payload.company or "Company"
    job_description = payload.job_description or ""
    apply_url = payload.apply_url or ""
    job_id = payload.job_id

    if payload.job_id:
        job_repo = JobRepository(db)
        job = job_repo.get(payload.job_id)
        if job:
            job_title = job.title
            company = job.company
            job_description = job.description or ""
            apply_url = job.apply_url

    result = tailor_resume(
        base_resume_text=current_user.base_resume_text,
        job_title=job_title,
        company=company,
        job_description=job_description,
    )
    score = score_resume_against_job(result.tailored_resume_text, job_description)

    return {
        "job_id": job_id,
        "job_title": job_title,
        "company": company,
        "job_description": job_description,
        "apply_url": apply_url,
        "original_resume_text": current_user.base_resume_text,
        "tailored_resume_text": result.tailored_resume_text,
        "summary": result.summary,
        "skills_order": ", ".join(result.skills_order),
        "ats_score": score.ats_score,
        "keyword_score": score.keyword_score,
        "cover_letter_text": result.cover_letter_text,
        "ai_version": result.ai_version,
    }


@router.get("", response_model=list[ResumeOut])
def list_resumes(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    repo = ResumeRepository(db)
    return repo.list_for_user(current_user.id)


@router.get("/{resume_id}/pdf")
def get_tailored_resume_pdf(
    resume_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Stream generated tailored resume PDF."""
    repo = ResumeRepository(db)
    resume = repo.get(resume_id)
    if not resume or resume.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Resume not found")

    if not resume.pdf_path or not os.path.exists(resume.pdf_path):
        raise HTTPException(status_code=404, detail="Tailored PDF file not found")

    return FileResponse(
        resume.pdf_path,
        media_type="application/pdf",
        filename=f"Resume_{resume.label.replace(' ', '_')}.pdf",
    )

