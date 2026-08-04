import uuid
import enum
from datetime import datetime

from sqlalchemy import String, DateTime, Text, ForeignKey, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ApplicationStatus(str, enum.Enum):
    pending = "pending"        # matched, resume tailored, not yet applied
    applied = "applied"        # user confirmed they applied
    rejected = "rejected"
    interview = "interview"
    offer = "offer"
    withdrawn = "withdrawn"
    duplicate = "duplicate"
    failed = "failed"


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False)
    resume_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("resumes.id"), nullable=True)

    status: Mapped[ApplicationStatus] = mapped_column(
        Enum(ApplicationStatus), default=ApplicationStatus.pending, nullable=False
    )
    cover_letter_text: Mapped[str] = mapped_column(Text, nullable=True)
    cover_letter_pdf_path: Mapped[str] = mapped_column(String(500), nullable=True)
    ai_version: Mapped[str] = mapped_column(String(100), nullable=True, default="claude-3-5-sonnet")
    notes: Mapped[str] = mapped_column(Text, nullable=True)


    applied_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    status_updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="applications")
    job: Mapped["Job"] = relationship(back_populates="applications")
    resume: Mapped["Resume"] = relationship(back_populates="applications")
