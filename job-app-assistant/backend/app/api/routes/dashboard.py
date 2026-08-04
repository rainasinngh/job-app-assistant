from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.repositories.application_repo import ApplicationRepository
from app.repositories.job_repo import JobRepository
from app.schemas.application import DashboardStats

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=DashboardStats)
def get_stats(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app_repo = ApplicationRepository(db)
    job_repo = JobRepository(db)

    counts = app_repo.status_counts(current_user.id)

    return DashboardStats(
        total_jobs_found=job_repo.count(),
        total_applied=counts.get("applied", 0),
        pending=counts.get("pending", 0),
        rejected=counts.get("rejected", 0),
        interview=counts.get("interview", 0),
        offer=counts.get("offer", 0),
        failed=counts.get("failed", 0),
        duplicate=counts.get("duplicate", 0),
        withdrawn=counts.get("withdrawn", 0),
        applications_by_day=app_repo.applications_by_period(current_user.id, "day"),
        applications_by_week=app_repo.applications_by_period(current_user.id, "week"),
        applications_by_month=app_repo.applications_by_period(current_user.id, "month"),
    )
