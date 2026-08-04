import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.job import Job


class JobRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, job_id: uuid.UUID) -> Optional[Job]:
        return self.db.get(Job, job_id)

    def get_by_source_external_id(self, source: str, external_id: str) -> Optional[Job]:
        stmt = select(Job).where(Job.source == source, Job.external_id == external_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def list(self, limit: int = 100, offset: int = 0, min_match_score: Optional[float] = None) -> list[Job]:
        stmt = select(Job).order_by(Job.discovered_at.desc()).offset(offset).limit(limit)
        if min_match_score is not None:
            stmt = stmt.where(Job.match_score >= min_match_score)
        return list(self.db.execute(stmt).scalars().all())

    def count(self) -> int:
        return self.db.query(Job).count()

    def create(self, job: Job) -> Job:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def update(self, job: Job) -> Job:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def exists(self, source: str, external_id: str) -> bool:
        return self.get_by_source_external_id(source, external_id) is not None
