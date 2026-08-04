import os
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.security import hash_password, verify_password, create_access_token, get_current_user
from app.models.user import User
from app.schemas.auth import UserCreate, UserOut, Token, BaseResumeUpdate, ProfileUpdate
from app.services.pdf_service import extract_text_from_pdf, PDFExtractionError

router = APIRouter(prefix="/api/auth", tags=["auth"])

STORAGE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "storage")


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    token = create_access_token(subject=str(user.id))
    return Token(access_token=token)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/me/base-resume", response_model=UserOut)
def update_base_resume(
    payload: BaseResumeUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.base_resume_text = payload.base_resume_text
    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.put("/me/profile", response_model=UserOut)
def update_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Single endpoint the frontend profile panel submits to — resume text
    plus the search criteria that drives job discovery for this user."""
    current_user.base_resume_text = payload.base_resume_text
    current_user.target_roles = ",".join(r.strip() for r in payload.target_roles if r.strip())
    current_user.target_locations = ",".join(l.strip() for l in payload.target_locations if l.strip())
    current_user.target_skills = ",".join(s.strip() for s in payload.target_skills if s.strip())
    current_user.min_experience_years = payload.min_experience_years
    current_user.remote_only = payload.remote_only

    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/me/base-resume/pdf", response_model=UserOut)
async def upload_base_resume_pdf(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a PDF resume, store original file, extract text, and update base resume."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files (.pdf) are supported.")

    contents = await file.read()
    try:
        extracted_text = extract_text_from_pdf(contents)
    except PDFExtractionError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Save original PDF file to disk
    pdf_dir = os.path.join(STORAGE_DIR, "resumes")
    os.makedirs(pdf_dir, exist_ok=True)
    pdf_file_path = os.path.join(pdf_dir, f"base_{current_user.id}.pdf")

    with open(pdf_file_path, "wb") as f:
        f.write(contents)

    current_user.base_resume_text = extracted_text
    current_user.base_resume_pdf_path = pdf_file_path
    current_user.base_resume_filename = file.filename

    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/me/base-resume/pdf")
def get_base_resume_pdf(current_user: User = Depends(get_current_user)):
    """Stream original base resume PDF for browser preview or download."""
    if not current_user.base_resume_pdf_path or not os.path.exists(current_user.base_resume_pdf_path):
        raise HTTPException(status_code=404, detail="No original PDF resume found for this user.")

    filename = current_user.base_resume_filename or "resume.pdf"
    return FileResponse(
        current_user.base_resume_pdf_path,
        media_type="application/pdf",
        filename=filename,
    )


