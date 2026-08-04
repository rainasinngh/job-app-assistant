from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.security import get_current_user, get_current_user_optional
from app.models.user import User
from app.repositories.job_repo import JobRepository
from app.schemas.job import JobOut, JobDetail, JobSearchRequest, ScoreRequest
from app.services.job_discovery_service import run_job_discovery
from app.services.scoring_service import score_resume_against_job

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.post("/discover")
def discover_jobs(
    payload: JobSearchRequest,
    current_user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    # Explicit request body fields win. If not provided and a user is
    # logged in, fall back to their profile. Otherwise fall back to the
    # static .env defaults (handled inside run_job_discovery).
    keywords = payload.keywords
    locations = payload.locations

    if current_user:
        if not keywords and current_user.target_roles:
            keywords = [k for k in current_user.target_roles.split(",") if k]
        if not locations and current_user.target_locations:
            locations = [l for l in current_user.target_locations.split(",") if l]

    result = run_job_discovery(db, keywords=keywords, locations=locations)
    return result


@router.get("", response_model=list[JobOut])
def list_jobs(
    limit: int = Query(50, le=200),
    offset: int = 0,
    min_match_score: float | None = None,
    work_mode: str | None = None,
    query: str | None = None,
    location: str | None = None,
    posted_within: str | None = None,
    db: Session = Depends(get_db),
):
    repo = JobRepository(db)
    return repo.list(
        limit=limit,
        offset=offset,
        min_match_score=min_match_score,
        work_mode=work_mode,
        query=query,
        location=location,
        posted_within=posted_within,
    )



@router.get("/{job_id}", response_model=JobDetail)
def get_job(job_id: str, db: Session = Depends(get_db)):
    repo = JobRepository(db)
    job = repo.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("/{job_id}/score", response_model=JobOut)
def score_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = JobRepository(db)
    job = repo.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if not current_user.base_resume_text:
        raise HTTPException(status_code=400, detail="Set your profile first (PUT /api/auth/me/profile)")

    result = score_resume_against_job(current_user.base_resume_text, job.description or "")
    job.match_score = result.match_score
    job.keyword_score = result.keyword_score
    job.ats_score = result.ats_score
    job.missing_skills = ", ".join(result.missing_skills)
    return repo.update(job)
