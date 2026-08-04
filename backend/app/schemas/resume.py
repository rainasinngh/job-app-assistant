import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_id: Optional[uuid.UUID] = None
    label: str
    tailored_text: str
    summary: Optional[str] = None
    skills_order: Optional[str] = None
    ats_score: Optional[float] = None
    keyword_score: Optional[float] = None
    pdf_path: Optional[str] = None
    ai_version: Optional[str] = None
    created_at: datetime



class TailorRequest(BaseModel):
    job_id: uuid.UUID


class TailorFreeformRequest(BaseModel):
    job_description: str
    label: str = "Untitled"


class TailorPreviewRequest(BaseModel):
    job_id: Optional[str] = None
    job_title: Optional[str] = None
    company: Optional[str] = None
    job_description: Optional[str] = None
    apply_url: Optional[str] = None

