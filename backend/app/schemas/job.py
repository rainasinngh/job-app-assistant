import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source: str
    title: str
    company: str
    location: Optional[str] = None
    remote: bool
    apply_url: str
    posted_at: Optional[datetime] = None
    discovered_at: datetime
    match_score: Optional[float] = None
    keyword_score: Optional[float] = None
    ats_score: Optional[float] = None
    missing_skills: Optional[str] = None


class JobDetail(JobOut):
    description: Optional[str] = None


class JobSearchRequest(BaseModel):
    keywords: Optional[list[str]] = None
    locations: Optional[list[str]] = None
    remote_only: bool = False


class ScoreRequest(BaseModel):
    job_id: uuid.UUID
