import uuid
from typing import Optional

from pydantic import BaseModel, EmailStr, ConfigDict


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    email: EmailStr
    full_name: str
    base_resume_text: Optional[str] = None
    base_resume_pdf_path: Optional[str] = None
    base_resume_filename: Optional[str] = None
    target_roles: Optional[str] = None

    target_locations: Optional[str] = None
    target_skills: Optional[str] = None
    min_experience_years: Optional[int] = None
    remote_only: bool = False


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class BaseResumeUpdate(BaseModel):
    base_resume_text: str


class ProfileUpdate(BaseModel):
    """Full search + resume profile — what the frontend's profile panel submits."""
    base_resume_text: str
    target_roles: list[str] = []
    target_locations: list[str] = []
    target_skills: list[str] = []
    min_experience_years: Optional[int] = None
    remote_only: bool = False
