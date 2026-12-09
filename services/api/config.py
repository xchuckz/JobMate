import os
import secrets
from pydantic_settings import BaseSettings

_DEFAULT_RUNTIME_SECRET = secrets.token_urlsafe(48)


class Settings(BaseSettings):
    app_name: str = "Career Platform Gateway API"
    environment: str = os.getenv("ENVIRONMENT", "development")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./career_platform.db")
    jwt_secret: str = os.getenv("JWT_SECRET") or _DEFAULT_RUNTIME_SECRET
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    allowed_origin: str = os.getenv(
        "ALLOWED_ORIGIN",
        "http://localhost:5173,http://localhost:3000,http://localhost:80,http://localhost:8080",
    )

    # Microservice URLs
    resume_service_url: str = os.getenv("RESUME_SERVICE_URL", "http://localhost:8001")
    interview_service_url: str = os.getenv("INTERVIEW_SERVICE_URL", "http://localhost:8002")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
