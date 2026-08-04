import uuid
import enum
from datetime import datetime

from sqlalchemy import String, DateTime, Text, Enum, Float, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class JobSource(str, enum.Enum):
    greenhouse = "greenhouse"
    lever = "lever"
    ashby = "ashby"
    smartrecruiters = "smartrecruiters"
    workday = "workday"
    google_jobs = "google_jobs"
    indeed = "indeed"
    linkedin = "linkedin"
    remotive = "remotive"
    arbeitnow = "arbeitnow"
    manual = "manual"


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        UniqueConstraint("source", "external_id", name="uq_job_source_external_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    source: Mapped[JobSource] = mapped_column(Enum(JobSource), nullable=False)
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[str] = mapped_column(String(255), nullable=True)
    remote: Mapped[bool] = mapped_column(default=False)
    work_mode: Mapped[str] = mapped_column(String(50), nullable=True, default="onsite")  # remote, hybrid, onsite
    job_type: Mapped[str] = mapped_column(String(50), nullable=True)  # full-time, part-time, contract
    experience_level: Mapped[str] = mapped_column(String(50), nullable=True)  # entry, mid, senior, lead

    description: Mapped[str] = mapped_column(Text, nullable=True)
    apply_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    posted_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    discovered_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Scoring, computed once a user runs matching against this job
    match_score: Mapped[float] = mapped_column(Float, nullable=True)
    keyword_score: Mapped[float] = mapped_column(Float, nullable=True)
    ats_score: Mapped[float] = mapped_column(Float, nullable=True)
    missing_skills: Mapped[str] = mapped_column(Text, nullable=True)  # comma-separated

    applications: Mapped[list["Application"]] = relationship(back_populates="job")
