import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class TailoringTaskCreate(BaseModel):
    job_id: Optional[uuid.UUID] = None
    job_title: Optional[str] = None
    company: Optional[str] = None
    job_description: Optional[str] = None
    apply_url: Optional[str] = None
    workflow: str = "job"


class TailoringTaskApprove(BaseModel):
    tailored_resume_text: Optional[str] = None
    cover_letter_text: Optional[str] = None


class TailoringTaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_id: Optional[uuid.UUID] = None
    workflow: str
    status: str
    progress_step: str
    progress_percent: int
    error: Optional[str] = None
    job_title: str
    company: str
    job_description: str
    apply_url: str
    original_resume_text: str
    tailored_resume_text: Optional[str] = None
    cover_letter_text: Optional[str] = None
    summary: Optional[str] = None
    skills_order: Optional[str] = None
    ats_score: Optional[float] = None
    keyword_score: Optional[float] = None
    ai_version: Optional[str] = None
    resume_id: Optional[uuid.UUID] = None
    resume_pdf_path: Optional[str] = None
    cover_letter_pdf_path: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
