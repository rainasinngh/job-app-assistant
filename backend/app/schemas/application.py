import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models.application import ApplicationStatus


class ApplicationCreate(BaseModel):
    job_id: uuid.UUID
    resume_id: Optional[uuid.UUID] = None
    cover_letter_text: Optional[str] = None
    notes: Optional[str] = None


class ApproveApplicationRequest(BaseModel):
    job_id: Optional[uuid.UUID] = None
    job_title: str
    company: str
    job_description: Optional[str] = None
    apply_url: Optional[str] = None
    tailored_resume_text: str
    summary: Optional[str] = None
    skills_order: Optional[str] = None
    ats_score: Optional[float] = None
    keyword_score: Optional[float] = None
    cover_letter_text: Optional[str] = None
    ai_version: Optional[str] = "claude-3-5-sonnet"



class ApplicationStatusUpdate(BaseModel):
    status: ApplicationStatus
    notes: Optional[str] = None


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_id: uuid.UUID
    resume_id: Optional[uuid.UUID] = None
    status: ApplicationStatus
    cover_letter_text: Optional[str] = None
    cover_letter_pdf_path: Optional[str] = None
    ai_version: Optional[str] = None
    notes: Optional[str] = None
    applied_at: Optional[datetime] = None
    status_updated_at: datetime
    created_at: datetime



class DashboardStats(BaseModel):
    total_jobs_found: int
    total_applied: int
    pending: int
    rejected: int
    interview: int
    offer: int
    failed: int
    duplicate: int
    withdrawn: int
    applications_by_day: dict[str, int]
    applications_by_week: dict[str, int]
    applications_by_month: dict[str, int]
