import uuid
from datetime import datetime

from sqlalchemy import String, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class AutomationLog(Base):
    __tablename__ = "automation_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    step: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g. "job_discovery", "tailoring"
    level: Mapped[str] = mapped_column(String(20), default="info")  # info | warning | error
    message: Mapped[str] = mapped_column(Text, nullable=False)
    context: Mapped[str] = mapped_column(Text, nullable=True)  # JSON-serialized extra data
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
