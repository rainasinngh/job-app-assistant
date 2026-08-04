from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.application import Application, ApplicationStatus
from app.repositories.application_repo import ApplicationRepository
from app.schemas.application import ApplicationCreate, ApplicationOut, ApplicationStatusUpdate

router = APIRouter(prefix="/api/applications", tags=["applications"])


@router.get("", response_model=list[ApplicationOut])
def list_applications(
    status: ApplicationStatus | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = ApplicationRepository(db)
    return repo.list_for_user(current_user.id, status=status)


@router.post("", response_model=ApplicationOut)
def create_application(
    payload: ApplicationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = ApplicationRepository(db)
    existing = repo.get_by_job_for_user(current_user.id, payload.job_id)
    if existing:
        raise HTTPException(status_code=409, detail="Application for this job already exists")

    application = Application(
        user_id=current_user.id,
        job_id=payload.job_id,
        resume_id=payload.resume_id,
        cover_letter_text=payload.cover_letter_text,
        notes=payload.notes,
        status=ApplicationStatus.pending,
    )
    return repo.create(application)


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
