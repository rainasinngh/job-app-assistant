import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.application import Application, ApplicationStatus


class ApplicationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, application_id: uuid.UUID) -> Optional[Application]:
        return self.db.get(Application, application_id)

    def get_by_job_for_user(self, user_id: uuid.UUID, job_id: uuid.UUID) -> Optional[Application]:
        stmt = select(Application).where(
            Application.user_id == user_id, Application.job_id == job_id
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_for_user(
        self, user_id: uuid.UUID, status: Optional[ApplicationStatus] = None, limit: int = 100, offset: int = 0
    ) -> list[Application]:
        stmt = select(Application).where(Application.user_id == user_id)
        if status:
            stmt = stmt.where(Application.status == status)
        stmt = stmt.order_by(Application.created_at.desc()).offset(offset).limit(limit)
        return list(self.db.execute(stmt).scalars().all())

    def create(self, application: Application) -> Application:
        self.db.add(application)
        self.db.commit()
        self.db.refresh(application)
        return application

    def update(self, application: Application) -> Application:
        application.status_updated_at = datetime.utcnow()
        self.db.add(application)
        self.db.commit()
        self.db.refresh(application)
        return application

    def status_counts(self, user_id: uuid.UUID) -> dict[str, int]:
        stmt = (
            select(Application.status, func.count(Application.id))
            .where(Application.user_id == user_id)
            .group_by(Application.status)
        )
        return {status.value: count for status, count in self.db.execute(stmt).all()}

    def applications_by_period(self, user_id: uuid.UUID, trunc: str) -> dict[str, int]:
        # trunc: 'day' | 'week' | 'month'
        period = func.date_trunc(trunc, Application.applied_at)
        stmt = (
            select(period, func.count(Application.id))
            .where(Application.user_id == user_id, Application.applied_at.isnot(None))
            .group_by(period)
            .order_by(period)
        )
        results = self.db.execute(stmt).all()
        return {row[0].strftime("%Y-%m-%d"): row[1] for row in results if row[0] is not None}
