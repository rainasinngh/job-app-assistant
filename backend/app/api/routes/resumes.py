from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.resume import Resume
from app.repositories.job_repo import JobRepository
from app.repositories.resume_repo import ResumeRepository
from app.schemas.resume import ResumeOut, TailorRequest, TailorFreeformRequest
from app.services.tailoring_service import tailor_resume
from app.services.scoring_service import score_resume_against_job

router = APIRouter(prefix="/api/resumes", tags=["resumes"])


@router.get("", response_model=list[ResumeOut])
def list_resumes(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    repo = ResumeRepository(db)
    return repo.list_for_user(current_user.id)


@router.post("/tailor", response_model=ResumeOut)
def tailor_for_job(
    payload: TailorRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.base_resume_text:
        raise HTTPException(status_code=400, detail="Set your base resume first (PUT /api/auth/me/base-resume)")

    job_repo = JobRepository(db)
    job = job_repo.get(payload.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    result = tailor_resume(
        base_resume_text=current_user.base_resume_text,
        job_title=job.title,
        company=job.company,
        job_description=job.description or "",
    )
    score = score_resume_against_job(result.tailored_resume_text, job.description or "")

    resume = Resume(
        user_id=current_user.id,
        job_id=job.id,
        label=f"{job.company} - {job.title}",
        tailored_text=result.tailored_resume_text,
        summary=result.summary,
        skills_order=", ".join(result.skills_order),
        ats_score=score.ats_score,
        keyword_score=score.keyword_score,
    )
    resume_repo = ResumeRepository(db)
    return resume_repo.create(resume)


@router.post("/tailor-freeform", response_model=ResumeOut)
def tailor_for_freeform_jd(
    payload: TailorFreeformRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """For LinkedIn/Naukri/etc jobs where there's no public API — paste the JD in manually."""
    if not current_user.base_resume_text:
        raise HTTPException(status_code=400, detail="Set your base resume first (PUT /api/auth/me/base-resume)")

    result = tailor_resume(
        base_resume_text=current_user.base_resume_text,
        job_title=payload.label,
        company="",
        job_description=payload.job_description,
    )
    score = score_resume_against_job(result.tailored_resume_text, payload.job_description)

    resume = Resume(
        user_id=current_user.id,
        job_id=None,
        label=payload.label,
        tailored_text=result.tailored_resume_text,
        summary=result.summary,
        skills_order=", ".join(result.skills_order),
        ats_score=score.ats_score,
        keyword_score=score.keyword_score,
    )
    resume_repo = ResumeRepository(db)
    return resume_repo.create(resume)
