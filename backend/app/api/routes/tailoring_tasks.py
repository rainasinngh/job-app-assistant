import os
import uuid
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import SessionLocal, get_db
from app.models.application import Application, ApplicationStatus
from app.models.job import Job, JobSource
from app.models.resume import Resume
from app.models.tailoring_task import TailoringTask
from app.models.user import User
from app.repositories.application_repo import ApplicationRepository
from app.repositories.job_repo import JobRepository
from app.schemas.application import ApplicationOut
from app.schemas.tailoring_task import TailoringTaskApprove, TailoringTaskCreate, TailoringTaskOut
from app.services.pdf_generator import generate_cover_letter_pdf, generate_resume_pdf
from app.services.scoring_service import score_resume_against_job
from app.services.tailoring_service import tailor_resume

router = APIRouter(prefix="/api/tailoring-tasks", tags=["tailoring-tasks"])
STORAGE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "storage")


def _set_progress(db: Session, task: TailoringTask, step: str, percent: int) -> None:
    task.status = "running"
    task.progress_step = step
    task.progress_percent = percent
    db.commit()


def _run_task(task_id: str) -> None:
    """Runs after the request returns; progress is persisted for polling clients."""
    db = SessionLocal()
    try:
        task = db.get(TailoringTask, task_id)
        if not task or task.status == "cancelled":
            return
        _set_progress(db, task, "Reading Resume", 10)
        _set_progress(db, task, "Analyzing JD", 30)
        _set_progress(db, task, "Tailoring Resume", 55)
        result = tailor_resume(task.original_resume_text, task.job_title, task.company, task.job_description)
        if task.status == "cancelled":
            return
        task.tailored_resume_text = result.tailored_resume_text
        task.summary = result.summary
        task.skills_order = ", ".join(result.skills_order)
        task.ai_version = result.ai_version
        score = score_resume_against_job(result.tailored_resume_text, task.job_description)
        task.ats_score = score.ats_score
        task.keyword_score = score.keyword_score
        _set_progress(db, task, "Generating Cover Letter", 75)
        task.cover_letter_text = result.cover_letter_text
        _set_progress(db, task, "Formatting PDFs", 90)
        task.status = "complete"
        task.progress_step = "Complete"
        task.progress_percent = 100
        task.completed_at = datetime.utcnow()
        db.commit()
    except Exception as exc:
        task = db.get(TailoringTask, task_id)
        if task:
            task.status = "failed"
            task.error = str(exc)
            db.commit()
    finally:
        db.close()


def _owned_task(db: Session, task_id: str, user_id: uuid.UUID) -> TailoringTask:
    task = db.get(TailoringTask, task_id)
    if not task or task.user_id != user_id:
        raise HTTPException(status_code=404, detail="Tailoring task not found")
    return task


@router.post("", response_model=TailoringTaskOut, status_code=202)
def create_task(payload: TailoringTaskCreate, background_tasks: BackgroundTasks, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not current_user.base_resume_text:
        raise HTTPException(status_code=400, detail="Upload a base resume PDF before tailoring.")
    workflow = payload.workflow if payload.workflow in {"job", "manual"} else "job"
    job = JobRepository(db).get(str(payload.job_id)) if payload.job_id else None
    if payload.job_id and not job:
        raise HTTPException(status_code=404, detail="Job not found")
    title = job.title if job else (payload.job_title or "Position")
    company = job.company if job else (payload.company or "Company")
    description = job.description if job else (payload.job_description or "")
    if not description.strip():
        raise HTTPException(status_code=400, detail="A job description is required.")
    task = TailoringTask(
        user_id=current_user.id, job_id=job.id if job else None, workflow=workflow,
        job_title=title, company=company, job_description=description, apply_url=job.apply_url if job else (payload.apply_url or ""),
        original_resume_text=current_user.base_resume_text,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    background_tasks.add_task(_run_task, str(task.id))
    return task


@router.get("/{task_id}", response_model=TailoringTaskOut)
def get_task(task_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _owned_task(db, task_id, current_user.id)


@router.post("/{task_id}/regenerate", response_model=TailoringTaskOut, status_code=202)
def regenerate_task(task_id: str, background_tasks: BackgroundTasks, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = _owned_task(db, task_id, current_user.id)
    if task.status == "approved":
        raise HTTPException(status_code=409, detail="Approved documents cannot be regenerated.")
    task.status, task.progress_step, task.progress_percent, task.error = "queued", "Reading Resume", 0, None
    task.tailored_resume_text = task.cover_letter_text = None
    db.commit()
    db.refresh(task)
    background_tasks.add_task(_run_task, str(task.id))
    return task


@router.post("/{task_id}/cancel", response_model=TailoringTaskOut)
def cancel_task(task_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = _owned_task(db, task_id, current_user.id)
    if task.status not in {"approved", "complete"}:
        task.status, task.progress_step = "cancelled", "Cancelled"
        db.commit()
        db.refresh(task)
    return task


@router.post("/{task_id}/approve", response_model=ApplicationOut | TailoringTaskOut)
def approve_task(task_id: str, payload: TailoringTaskApprove, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = _owned_task(db, task_id, current_user.id)
    if task.status != "complete":
        raise HTTPException(status_code=409, detail="Only completed tailoring tasks can be approved.")
    if payload.tailored_resume_text:
        task.tailored_resume_text = payload.tailored_resume_text
    if payload.cover_letter_text:
        task.cover_letter_text = payload.cover_letter_text
    resume_id = uuid.uuid4()
    resume_dir, cover_dir = os.path.join(STORAGE_DIR, "resumes"), os.path.join(STORAGE_DIR, "cover_letters")
    os.makedirs(resume_dir, exist_ok=True); os.makedirs(cover_dir, exist_ok=True)
    resume_pdf_path = os.path.join(resume_dir, f"tailored_{resume_id}.pdf")
    cover_pdf_path = os.path.join(cover_dir, f"cl_{task.id}.pdf")
    generate_resume_pdf(current_user.full_name, current_user.email, task.job_title, task.company, task.summary or "", task.skills_order or "", task.tailored_resume_text or "", resume_pdf_path)
    generate_cover_letter_pdf(current_user.full_name, current_user.email, task.company, task.job_title, task.cover_letter_text or "", cover_pdf_path)
    resume = Resume(id=resume_id, user_id=current_user.id, job_id=task.job_id, label=f"{task.company} - {task.job_title}", tailored_text=task.tailored_resume_text or "", summary=task.summary, skills_order=task.skills_order, ats_score=task.ats_score, keyword_score=task.keyword_score, pdf_path=resume_pdf_path, ai_version=task.ai_version)
    db.add(resume)
    task.resume_id, task.resume_pdf_path, task.cover_letter_pdf_path, task.status = resume_id, resume_pdf_path, cover_pdf_path, "approved"
    # Manual workflow intentionally saves documents only; it never creates a tracked application.
    if task.workflow == "manual":
        db.commit(); db.refresh(task)
        return task
    job = JobRepository(db).get(str(task.job_id)) if task.job_id else None
    if not job:
        job = Job(source=JobSource.manual, external_id=f"task_{task.id.hex}", title=task.job_title, company=task.company, description=task.job_description, apply_url=task.apply_url, posted_at=datetime.utcnow())
        db.add(job); db.flush(); task.job_id = job.id; resume.job_id = job.id
    repo = ApplicationRepository(db)
    existing = repo.get_by_job_for_user(current_user.id, job.id)
    if existing:
        existing.resume_id, existing.cover_letter_text, existing.cover_letter_pdf_path, existing.ai_version = resume_id, task.cover_letter_text, cover_pdf_path, task.ai_version
        db.commit(); db.refresh(existing)
        return existing
    application = Application(user_id=current_user.id, job_id=job.id, resume_id=resume_id, status=ApplicationStatus.pending, cover_letter_text=task.cover_letter_text, cover_letter_pdf_path=cover_pdf_path, ai_version=task.ai_version)
    db.add(application); db.commit(); db.refresh(application)
    return application


@router.get("/{task_id}/{document}/pdf")
def get_task_pdf(task_id: str, document: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = _owned_task(db, task_id, current_user.id)
    path = task.resume_pdf_path if document == "resume" else task.cover_letter_pdf_path if document == "cover-letter" else None
    if not path or not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Document PDF not found")
    filename = f"{document}-{task.company.replace(' ', '-')}.pdf"
    return FileResponse(path, media_type="application/pdf", filename=filename)
