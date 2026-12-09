import uuid
import datetime
from sqlalchemy import (
    Column,
    String,
    Text,
    Boolean,
    Integer,
    Float,
    DateTime,
    ForeignKey,
    Index,
    JSON,
)
from sqlalchemy.orm import relationship
from .database import Base


def generate_uuid():
    return str(uuid.uuid4())


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    profile = Column(JSON, default=dict)
    is_operator = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    # Relationships with CASCADE delete (FR-AUTH-5)
    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")
    resumes = relationship("Resume", back_populates="user", cascade="all, delete-orphan")
    job_descriptions = relationship("JobDescription", back_populates="user", cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="user", cascade="all, delete-orphan")
    interview_sessions = relationship("InterviewSession", back_populates="user", cascade="all, delete-orphan")
    jobs = relationship("JobRecord", back_populates="user", cascade="all, delete-orphan")


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_hash = Column(String(64), nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False)
    revoked = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utc_now)

    user = relationship("User", back_populates="refresh_tokens")


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    label = Column(String(255), nullable=False)
    file_blob = Column(Text, nullable=True)  # File path or base64
    raw_text = Column(Text, nullable=True)
    parsed = Column(JSON, default=dict)
    version = Column(Integer, default=1)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="resumes")
    analyses = relationship("Analysis", back_populates="resume", cascade="all, delete-orphan")

    __table_args__ = (Index("idx_resumes_user_created", "user_id", "created_at"),)


class JobDescription(Base):
    __tablename__ = "job_descriptions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    company = Column(String(255), nullable=False)
    title = Column(String(255), nullable=False)
    raw_text = Column(Text, nullable=False)
    parsed = Column(JSON, default=dict)
    url = Column(String(1024), nullable=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="job_descriptions")
    analyses = relationship("Analysis", back_populates="jd", cascade="all, delete-orphan")

    __table_args__ = (Index("idx_jds_user_created", "user_id", "created_at"),)


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    resume_id = Column(String(36), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False)
    jd_id = Column(
        String(36),
        ForeignKey("job_descriptions.id", ondelete="CASCADE"),
        nullable=False,
    )
    score = Column(Float, nullable=False)
    breakdown = Column(JSON, default=dict)
    missing_skills = Column(JSON, default=list)
    created_at = Column(DateTime, default=utc_now)

    resume = relationship("Resume", back_populates="analyses")
    jd = relationship("JobDescription", back_populates="analyses")
    tailored_resumes = relationship("TailoredResume", back_populates="analysis", cascade="all, delete-orphan")


class TailoredResume(Base):
    __tablename__ = "tailored_resumes"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    analysis_id = Column(String(36), ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False)
    content = Column(JSON, default=dict)
    exported_files = Column(JSON, default=dict)
    created_at = Column(DateTime, default=utc_now)

    analysis = relationship("Analysis", back_populates="tailored_resumes")


class Application(Base):
    __tablename__ = "applications"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    company = Column(String(255), nullable=False)
    role = Column(String(255), nullable=False)
    jd_id = Column(
        String(36),
        ForeignKey("job_descriptions.id", ondelete="SET NULL"),
        nullable=True,
    )
    resume_id = Column(String(36), ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(50), default="wishlist")  # wishlist, applied, OA, interview, offer, rejected, withdrawn
    applied_on = Column(DateTime, nullable=True)
    followup_on = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="applications")
    events = relationship("ApplicationEvent", back_populates="application", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_applications_user_status", "user_id", "status"),
        Index("idx_applications_user_created", "user_id", "created_at"),
    )


class ApplicationEvent(Base):
    __tablename__ = "application_events"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    application_id = Column(String(36), ForeignKey("applications.id", ondelete="CASCADE"), nullable=False)
    from_status = Column(String(50), nullable=True)
    to_status = Column(String(50), nullable=False)
    at = Column(DateTime, default=utc_now)

    application = relationship("Application", back_populates="events")


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    application_id = Column(String(36), ForeignKey("applications.id", ondelete="SET NULL"), nullable=True)
    company = Column(String(255), nullable=True)
    role = Column(String(255), nullable=True)
    mode = Column(String(50), default="mixed")  # behavioural, technical, resume deep-dive, JD-targeted, mixed
    difficulty = Column(String(50), default="medium")  # easy, medium, hard
    status = Column(String(50), default="in_progress")  # in_progress, completed, abandoned
    overall_score = Column(Float, nullable=True)
    summary = Column(JSON, default=dict)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="interview_sessions")
    turns = relationship(
        "InterviewTurn",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="InterviewTurn.idx",
    )

    __table_args__ = (Index("idx_interview_user_created", "user_id", "created_at"),)


class InterviewTurn(Base):
    __tablename__ = "interview_turns"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    session_id = Column(
        String(36),
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    idx = Column(Integer, nullable=False)
    question = Column(Text, nullable=False)
    question_meta = Column(JSON, default=dict)
    answer = Column(Text, nullable=True)
    score = Column(JSON, default=dict)
    feedback = Column(JSON, default=dict)
    created_at = Column(DateTime, default=utc_now)

    session = relationship("InterviewSession", back_populates="turns")

    __table_args__ = (Index("idx_turns_session_idx", "session_id", "idx"),)


class JobRecord(Base):
    __tablename__ = "jobs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    type = Column(String(50), nullable=False)  # parse, analyse, export, summary
    status = Column(String(50), default="queued")  # queued, running, succeeded, failed
    result = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)
    attempts = Column(Integer, default=0)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="jobs")


class LLMUsage(Base):
    __tablename__ = "llm_usage"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    provider = Column(String(50), nullable=False)
    model = Column(String(100), nullable=False)
    task = Column(String(100), nullable=False)
    latency_ms = Column(Integer, default=0)
    tokens = Column(Integer, default=0)
    status = Column(String(50), default="success")
    at = Column(DateTime, default=utc_now)


class Company(Base):
    __tablename__ = "companies"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), unique=True, nullable=False, index=True)
    aliases = Column(JSON, default=list)
    sector = Column(String(100), nullable=True)


class Role(Base):
    __tablename__ = "roles"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    canonical_title = Column(String(255), unique=True, nullable=False, index=True)
    aliases = Column(JSON, default=list)
    level = Column(String(50), nullable=True)


class CompanyQuestion(Base):
    __tablename__ = "company_questions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_name = Column(String(255), nullable=False, index=True)
    role_name = Column(String(255), nullable=False, index=True)
    round_type = Column(String(50), nullable=False)  # OA, technical, HR, managerial
    topic = Column(String(100), nullable=False)
    difficulty = Column(String(50), default="medium")
    text = Column(Text, nullable=False)
    source_type = Column(String(50), default="curated_public")  # user_reported, curated_public, generated
    source_url = Column(String(1024), nullable=True)
    year_reported = Column(Integer, default=2024)
    report_count = Column(Integer, default=1)
    status = Column(String(50), default="approved")  # pending, approved, rejected
    created_at = Column(DateTime, default=utc_now)


class QuestionReport(Base):
    __tablename__ = "question_reports"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    question_id = Column(
        String(36),
        ForeignKey("company_questions.id", ondelete="SET NULL"),
        nullable=True,
    )
    company_name = Column(String(255), nullable=False)
    role_name = Column(String(255), nullable=False)
    round_type = Column(String(50), nullable=False)
    question_text = Column(Text, nullable=False)
    submitted_by = Column(String(36), nullable=False)  # Never exposed to other users in UI (FR-CQ-8)
    status = Column(String(50), default="pending")  # pending, approved, rejected
    reported_on = Column(DateTime, default=utc_now)
