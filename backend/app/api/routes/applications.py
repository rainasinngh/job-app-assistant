import os
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.job import Job, JobSource
from app.models.resume import Resume
from app.models.application import Application, ApplicationStatus
from app.repositories.application_repo import ApplicationRepository
from app.repositories.job_repo import JobRepository
from app.repositories.resume_repo import ResumeRepository
from app.schemas.application import ApplicationCreate, ApplicationOut, ApplicationStatusUpdate, ApproveApplicationRequest
from app.services.pdf_generator import generate_resume_pdf, generate_cover_letter_pdf

STORAGE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "storage")

router = APIRouter(prefix="/api/applications", tags=["applications"])


@router.get("", response_model=list[ApplicationOut])
def list_applications(
    status: ApplicationStatus | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = ApplicationRepository(db)
    return repo.list_for_user(current_user.id, status=status)


@router.post("/approve", response_model=ApplicationOut)
def approve_and_create_application(
    payload: ApproveApplicationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Approve a previewed tailored resume + cover letter:
    - Creates job record (if manual)
    - Generates PDF tailored resume & PDF cover letter
    - Saves Resume and Application entries
    """
    job_repo = JobRepository(db)
    job = None

    if payload.job_id:
        job = job_repo.get(str(payload.job_id))

    if not job:
        # Create manual job entry
        ext_id = f"manual_{uuid.uuid4().hex[:10]}"
        job = Job(
            source=JobSource.manual,
            external_id=ext_id,
            title=payload.job_title,
            company=payload.company,
            description=payload.job_description or "",
            apply_url=payload.apply_url or "",
            posted_at=datetime.utcnow(),
        )
        job = job_repo.create(job)

    # Check for existing application
    app_repo = ApplicationRepository(db)
    existing_app = app_repo.get_by_job_for_user(current_user.id, job.id)

    resume_id = uuid.uuid4()
    app_id = uuid.uuid4()

    # File paths for PDFs
    resume_pdf_dir = os.path.join(STORAGE_DIR, "resumes")
    cl_pdf_dir = os.path.join(STORAGE_DIR, "cover_letters")
    os.makedirs(resume_pdf_dir, exist_ok=True)
    os.makedirs(cl_pdf_dir, exist_ok=True)

    resume_pdf_path = os.path.join(resume_pdf_dir, f"tailored_{resume_id}.pdf")
    cl_pdf_path = os.path.join(cl_pdf_dir, f"cl_{app_id}.pdf")

    # Generate PDFs
    generate_resume_pdf(
        candidate_name=current_user.full_name,
        candidate_email=current_user.email,
        title=payload.job_title,
        company=payload.company,
        summary=payload.summary or "",
        skills_order=payload.skills_order or "",
        tailored_text=payload.tailored_resume_text,
        output_path=resume_pdf_path,
    )

    if payload.cover_letter_text:
        generate_cover_letter_pdf(
            candidate_name=current_user.full_name,
            candidate_email=current_user.email,
            company=payload.company,
            job_title=payload.job_title,
            cover_letter_text=payload.cover_letter_text,
            output_path=cl_pdf_path,
        )
    else:
        cl_pdf_path = None

    # Create Resume entry
    resume = Resume(
        id=resume_id,
        user_id=current_user.id,
        job_id=job.id,
        label=f"{payload.company} - {payload.job_title}",
        tailored_text=payload.tailored_resume_text,
        summary=payload.summary,
        skills_order=payload.skills_order,
        ats_score=payload.ats_score,
        keyword_score=payload.keyword_score,
        pdf_path=resume_pdf_path,
        ai_version=payload.ai_version or "claude-3-5-sonnet",
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    if existing_app:
        existing_app.resume_id = resume.id
        existing_app.cover_letter_text = payload.cover_letter_text
        existing_app.cover_letter_pdf_path = cl_pdf_path
        existing_app.ai_version = payload.ai_version or "claude-3-5-sonnet"
        existing_app.status_updated_at = datetime.utcnow()
        db.add(existing_app)
        db.commit()
        db.refresh(existing_app)
        return existing_app

    # Create Application entry
    application = Application(
        id=app_id,
        user_id=current_user.id,
        job_id=job.id,
        resume_id=resume.id,
        status=ApplicationStatus.pending,
        cover_letter_text=payload.cover_letter_text,
        cover_letter_pdf_path=cl_pdf_path,
        ai_version=payload.ai_version or "claude-3-5-sonnet",
        created_at=datetime.utcnow(),
    )
    return app_repo.create(application)


@router.get("/{application_id}/details")
def get_application_details(
    application_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve full application details, including job metadata, original resume, tailored resume, and cover letter."""
    app_repo = ApplicationRepository(db)
    application = app_repo.get(application_id)
    if not application or application.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Application not found")

    job_repo = JobRepository(db)
    job = job_repo.get(str(application.job_id))

    resume_repo = ResumeRepository(db)
    resume = resume_repo.get(str(application.resume_id)) if application.resume_id else None

    return {
        "id": str(application.id),
        "status": application.status.value,
        "company": job.company if job else "N/A",
        "title": job.title if job else "N/A",
        "apply_url": job.apply_url if job else "",
        "job_description": job.description if job else "",
        "location": job.location if job else "",
        "remote": job.remote if job else False,
        "original_resume_text": current_user.base_resume_text,
        "original_resume_has_pdf": bool(current_user.base_resume_pdf_path),
        "tailored_resume_id": str(resume.id) if resume else None,
        "tailored_resume_text": resume.tailored_text if resume else "",
        "tailored_resume_summary": resume.summary if resume else "",
        "tailored_resume_has_pdf": bool(resume and resume.pdf_path),
        "ats_score": resume.ats_score if resume else None,
        "keyword_score": resume.keyword_score if resume else None,
        "cover_letter_text": application.cover_letter_text or "",
        "cover_letter_has_pdf": bool(application.cover_letter_pdf_path),
        "ai_version": application.ai_version or "claude-3-5-sonnet",
        "notes": application.notes,
        "applied_at": application.applied_at.isoformat() if application.applied_at else None,
        "created_at": application.created_at.isoformat(),
        "status_updated_at": application.status_updated_at.isoformat(),
    }


@router.get("/{application_id}/cover-letter/pdf")
def get_cover_letter_pdf(
    application_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Stream generated cover letter PDF."""
    app_repo = ApplicationRepository(db)
    application = app_repo.get(application_id)
    if not application or application.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Application not found")

    if not application.cover_letter_pdf_path or not os.path.exists(application.cover_letter_pdf_path):
        raise HTTPException(status_code=404, detail="Cover letter PDF file not found")

    job_repo = JobRepository(db)
    job = job_repo.get(str(application.job_id))
    company_name = job.company.replace(" ", "_") if job else "Company"

    return FileResponse(
        application.cover_letter_pdf_path,
        media_type="application/pdf",
        filename=f"Cover_Letter_{company_name}.pdf",
    )


@router.patch("/{application_id}/status", response_model=ApplicationOut)
def update_status(
    application_id: str,
    payload: ApplicationStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = ApplicationRepository(db)
    application = repo.get(application_id)
    if not application or application.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Application not found")

    application.status = payload.status
    if payload.notes is not None:
        application.notes = payload.notes
    if payload.status == ApplicationStatus.applied and application.applied_at is None:
        application.applied_at = datetime.utcnow()

    return repo.update(application)

