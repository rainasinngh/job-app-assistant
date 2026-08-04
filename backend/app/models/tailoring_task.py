import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class TailoringTask(Base):
    """Persistent, reviewable resume-tailoring work item.

    Keeping the generated drafts here means generation never creates an
    application as a side effect. Approval is the only promotion step.
    """

    __tablename__ = "tailoring_tasks"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=True)
    workflow: Mapped[str] = mapped_column(String(20), nullable=False, default="job")  # job | manual
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="queued")
    progress_step: Mapped[str] = mapped_column(String(100), nullable=False, default="Reading Resume")
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error: Mapped[str] = mapped_column(Text, nullable=True)

    job_title: Mapped[str] = mapped_column(String(500), nullable=False)
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    job_description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    apply_url: Mapped[str] = mapped_column(String(1000), nullable=False, default="")
    original_resume_text: Mapped[str] = mapped_column(Text, nullable=False)
    tailored_resume_text: Mapped[str] = mapped_column(Text, nullable=True)
    cover_letter_text: Mapped[str] = mapped_column(Text, nullable=True)
    summary: Mapped[str] = mapped_column(Text, nullable=True)
    skills_order: Mapped[str] = mapped_column(Text, nullable=True)
    ats_score: Mapped[float] = mapped_column(nullable=True)
    keyword_score: Mapped[float] = mapped_column(nullable=True)
    ai_version: Mapped[str] = mapped_column(String(100), nullable=True)
    resume_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("resumes.id"), nullable=True)
    resume_pdf_path: Mapped[str] = mapped_column(String(500), nullable=True)
    cover_letter_pdf_path: Mapped[str] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
