from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


# --- Auth Schemas ---
class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, description="Minimum 10 characters (FR-AUTH-1)")


class UserLoginRequest(BaseModel):
    email: str  # str not EmailStr — login validates credentials, not format
    password: str


class UserProfileUpdate(BaseModel):
    target_roles: Optional[List[str]] = None
    experience_level: Optional[str] = None
    preferred_technologies: Optional[List[str]] = None


class UserResponse(BaseModel):
    id: str
    email: str
    profile: Dict[str, Any]
    is_operator: bool
    created_at: datetime

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# --- Resume & JD Schemas ---
class ResumeCreateRequest(BaseModel):
    label: str
    raw_text: str
    parsed: Optional[Dict[str, Any]] = None


class ResumeResponse(BaseModel):
    id: str
    label: str
    raw_text: Optional[str] = None
    parsed: Dict[str, Any]
    version: int
    created_at: datetime

    class Config:
        from_attributes = True


class JDCreateRequest(BaseModel):
    company: str
    title: str
    raw_text: str = Field(max_length=15000)
    url: Optional[str] = None


class JDResponse(BaseModel):
    id: str
    company: str
    title: str
    raw_text: str
    parsed: Dict[str, Any]
    url: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# --- Analysis Schemas ---
class AnalysisCreateRequest(BaseModel):
    resume_id: str
    jd_id: str


class AnalysisResponse(BaseModel):
    id: str
    resume_id: str
    jd_id: str
    score: float
    breakdown: Dict[str, Any]
    missing_skills: List[Dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True


class RewriteRequest(BaseModel):
    bullet_text: str
    job_context: Optional[str] = None
    resume_id: Optional[str] = None


class RewriteResponse(BaseModel):
    original_bullet: str
    variants: List[str]
    facts_used: List[str]


class CoverLetterRequest(BaseModel):
    resume_id: str
    jd_id: str


# --- Application Tracker Schemas ---
class ApplicationCreate(BaseModel):
    company: str
    role: str
    jd_id: Optional[str] = None
    resume_id: Optional[str] = None
    status: Optional[str] = "wishlist"
    applied_on: Optional[datetime] = None
    followup_on: Optional[datetime] = None
    notes: Optional[str] = None


class ApplicationUpdate(BaseModel):
    company: Optional[str] = None
    role: Optional[str] = None
    status: Optional[str] = None
    applied_on: Optional[datetime] = None
    followup_on: Optional[datetime] = None
    notes: Optional[str] = None


class ApplicationResponse(BaseModel):
    id: str
    company: str
    role: str
    jd_id: Optional[str] = None
    resume_id: Optional[str] = None
    status: str
    applied_on: Optional[datetime] = None
    followup_on: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- Interview Schemas ---
class InterviewSessionCreate(BaseModel):
    company: Optional[str] = None
    role: Optional[str] = None
    mode: str = "mixed"  # behavioural, technical, resume deep-dive, JD-targeted, mixed
    difficulty: str = "medium"  # easy, medium, hard
    question_count: int = Field(default=5, ge=3, le=10)
    application_id: Optional[str] = None
    resume_id: Optional[str] = None
    jd_id: Optional[str] = None


class AnswerSubmitRequest(BaseModel):
    answer: str = Field(max_length=3000)


class QuestionReportSubmit(BaseModel):
    company_name: str
    role_name: str
    round_type: str  # OA, technical, HR, managerial
    question_text: str
