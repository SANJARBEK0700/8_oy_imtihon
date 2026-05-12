from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, field_validator, model_validator
from app.models.models import UserRole, ApplyStatus, ExperienceLevel, JobType


# ─── Auth Schemas ───────────────────────────────────────────────────────────

class UserRegister(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: UserRole = UserRole.CANDIDATE

    @field_validator("password")
    @classmethod
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError("Parol kamida 8 ta belgidan iborat bo'lishi kerak")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class ChangePassword(BaseModel):
    old_password: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v):
        if len(v) < 8:
            raise ValueError("Yangi parol kamida 8 ta belgidan iborat bo'lishi kerak")
        return v


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AccessTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ─── User Schemas ────────────────────────────────────────────────────────────

class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    is_verified: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Candidate Profile Schemas ───────────────────────────────────────────────

class CandidateProfileCreate(BaseModel):
    phone: Optional[str] = None
    location: Optional[str] = None
    bio: Optional[str] = None
    skills: Optional[str] = None
    experience_level: Optional[ExperienceLevel] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None


class CandidateProfileUpdate(CandidateProfileCreate):
    pass


class CandidateProfileOut(CandidateProfileCreate):
    id: int
    user_id: int
    avatar_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ─── Company Profile Schemas ─────────────────────────────────────────────────

class CompanyProfileCreate(BaseModel):
    company_name: str
    description: Optional[str] = None
    website: Optional[str] = None
    location: Optional[str] = None
    industry: Optional[str] = None
    company_size: Optional[str] = None


class CompanyProfileUpdate(CompanyProfileCreate):
    company_name: Optional[str] = None


class CompanyProfileOut(CompanyProfileCreate):
    id: int
    user_id: int
    logo_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ─── Resume Schemas ──────────────────────────────────────────────────────────

class ResumeCreate(BaseModel):
    title: str
    is_primary: bool = False


class ResumeUpdate(BaseModel):
    title: Optional[str] = None
    is_primary: Optional[bool] = None


class ResumeOut(BaseModel):
    id: int
    user_id: int
    title: str
    file_path: str
    file_size: int
    is_primary: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ─── Vacancy Schemas ─────────────────────────────────────────────────────────

class VacancyCreate(BaseModel):
    title: str
    description: str
    requirements: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    location: Optional[str] = None
    job_type: JobType = JobType.FULL_TIME
    experience_level: Optional[ExperienceLevel] = None
    skills_required: Optional[str] = None
    deadline: Optional[datetime] = None

    @model_validator(mode="after")
    def validate_salary(self):
        if self.salary_min and self.salary_max:
            if self.salary_min > self.salary_max:
                raise ValueError("salary_min salary_max dan katta bo'lishi mumkin emas")
        return self


class VacancyUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    requirements: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    location: Optional[str] = None
    job_type: Optional[JobType] = None
    experience_level: Optional[ExperienceLevel] = None
    skills_required: Optional[str] = None
    is_active: Optional[bool] = None
    deadline: Optional[datetime] = None


class VacancyOut(BaseModel):
    id: int
    company_id: int
    title: str
    description: str
    requirements: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    location: Optional[str] = None
    job_type: JobType
    experience_level: Optional[ExperienceLevel] = None
    skills_required: Optional[str] = None
    is_active: bool
    deadline: Optional[datetime] = None
    views_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class VacancyListResponse(BaseModel):
    items: List[VacancyOut]
    total: int
    page: int
    size: int
    pages: int


# ─── Apply Schemas ───────────────────────────────────────────────────────────

class ApplyCreate(BaseModel):
    resume_id: Optional[int] = None
    cover_letter: Optional[str] = None


class ApplyStatusUpdate(BaseModel):
    status: ApplyStatus
    hr_note: Optional[str] = None


class ApplyOut(BaseModel):
    id: int
    candidate_id: int
    vacancy_id: int
    resume_id: Optional[int] = None
    cover_letter: Optional[str] = None
    status: ApplyStatus
    hr_note: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ─── Favorite Schemas ─────────────────────────────────────────────────────────

class FavoriteOut(BaseModel):
    id: int
    user_id: int
    vacancy_id: int
    created_at: datetime
    vacancy: Optional[VacancyOut] = None

    model_config = {"from_attributes": True}


# ─── Notification Schemas ─────────────────────────────────────────────────────

class NotificationOut(BaseModel):
    id: int
    user_id: int
    title: str
    message: str
    is_read: bool
    notification_type: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Common Schemas ───────────────────────────────────────────────────────────

class MessageResponse(BaseModel):
    message: str


class PaginationParams(BaseModel):
    page: int = 1
    size: int = 20

    @field_validator("page")
    @classmethod
    def validate_page(cls, v):
        if v < 1:
            raise ValueError("Sahifa raqami 1 dan kichik bo'lishi mumkin emas")
        return v

    @field_validator("size")
    @classmethod
    def validate_size(cls, v):
        if v < 1 or v > 100:
            raise ValueError("Hajm 1 dan 100 gacha bo'lishi kerak")
        return v
