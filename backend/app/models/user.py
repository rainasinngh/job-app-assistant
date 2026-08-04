import uuid
from datetime import datetime

from sqlalchemy import String, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)

    # Base resume content the tailoring engine draws from. This is the
    # single source of truth for real experience — the AI is only ever
    # allowed to reorder/reword this, never invent new content.
    base_resume_text: Mapped[str] = mapped_column(Text, nullable=True)
    base_resume_pdf_path: Mapped[str] = mapped_column(String(500), nullable=True)
    base_resume_filename: Mapped[str] = mapped_column(String(255), nullable=True)


    # Search profile — drives what job discovery pulls for this user.
    # Stored as comma-separated text for simplicity (matches how the
    # underlying .env defaults were already shaped).
    target_roles: Mapped[str] = mapped_column(Text, nullable=True)       # e.g. "platform engineer,cloud infrastructure engineer"
    target_locations: Mapped[str] = mapped_column(Text, nullable=True)   # e.g. "remote,delhi,noida,bengaluru"
    target_skills: Mapped[str] = mapped_column(Text, nullable=True)      # e.g. "terraform,kubernetes,aks,azure"
    min_experience_years: Mapped[int] = mapped_column(nullable=True)
    remote_only: Mapped[bool] = mapped_column(default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    resumes: Mapped[list["Resume"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    applications: Mapped[list["Application"]] = relationship(back_populates="user", cascade="all, delete-orphan")
