import json
from typing import Optional

from sqlalchemy.orm import Session

from app.models.automation_log import AutomationLog


def log_step(db: Session, step: str, message: str, level: str = "info", context: Optional[dict] = None) -> None:
    entry = AutomationLog(
        step=step,
        level=level,
        message=message,
        context=json.dumps(context) if context else None,
    )
    db.add(entry)
    db.commit()
