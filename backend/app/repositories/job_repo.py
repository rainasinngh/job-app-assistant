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

    def list(
        self,
        limit: int = 100,
        offset: int = 0,
        min_match_score: Optional[float] = None,
        work_mode: Optional[str] = None,
        query: Optional[str] = None,
        location: Optional[str] = None,
        posted_within: Optional[str] = None,
    ) -> list[Job]:
        stmt = select(Job)

        if min_match_score is not None:
            stmt = stmt.where(Job.match_score >= min_match_score)

        if work_mode and work_mode != "all":
            if work_mode == "remote":
                stmt = stmt.where(Job.remote.is_(True))
            elif work_mode == "hybrid":
                stmt = stmt.where(Job.work_mode == "hybrid")
            elif work_mode == "onsite":
                stmt = stmt.where(Job.remote.is_(False))

        if query:
            q = f"%{query.lower()}%"
            stmt = stmt.where(
                (Job.title.ilike(q)) | (Job.company.ilike(q)) | (Job.description.ilike(q))
            )

        if location:
            stmt = stmt.where(Job.location.ilike(f"%{location}%"))

        if posted_within and posted_within != "all":
            from datetime import timedelta, datetime
            now = datetime.utcnow()
            if posted_within == "24h":
                cutoff = now - timedelta(hours=24)
            elif posted_within == "3d":
                cutoff = now - timedelta(days=3)
            elif posted_within == "7d":
                cutoff = now - timedelta(days=7)
            elif posted_within == "30d":
                cutoff = now - timedelta(days=30)
            else:
                cutoff = None
            if cutoff:
                stmt = stmt.where(Job.discovered_at >= cutoff)

        stmt = stmt.order_by(Job.posted_at.desc().nullslast(), Job.discovered_at.desc()).offset(offset).limit(limit)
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
