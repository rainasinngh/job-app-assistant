import uuid
from datetime import datetime

from sqlalchemy import String, DateTime, Text, ForeignKey, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Resume(Base):
    """A tailored resume variant generated for a specific job.

    The engine only reorders/rewrites content already present in the
    user's base_resume_text — it does not invent employers, titles,
    dates, or skills that aren't in the source material.
    """

    __tablename__ = "resumes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=True)

    label: Mapped[str] = mapped_column(String(255), nullable=False)  # e.g. "Acme - Platform Engineer v1"
    tailored_text: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=True)
    skills_order: Mapped[str] = mapped_column(Text, nullable=True)  # comma-separated, ranked

    ats_score: Mapped[float] = mapped_column(Float, nullable=True)
    keyword_score: Mapped[float] = mapped_column(Float, nullable=True)
    pdf_path: Mapped[str] = mapped_column(String(500), nullable=True)
    ai_version: Mapped[str] = mapped_column(String(100), nullable=True, default="claude-3-5-sonnet")


    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="resumes")
    job: Mapped["Job"] = relationship()
    applications: Mapped[list["Application"]] = relationship(back_populates="resume")
