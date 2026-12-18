import os
import secrets
from pathlib import Path
from pydantic import ConfigDict
from pydantic_settings import BaseSettings


def _load_or_create_jwt_secret() -> str:
    env_secret = os.getenv("JWT_SECRET", "").strip()
    if env_secret:
        return env_secret

    env_name = os.getenv("ENVIRONMENT", "development").lower()
    if env_name == "production":
        raise RuntimeError("JWT_SECRET environment variable must be set in production.")

    # Persist a shared dev/test secret across worker processes and restarts (gitignored)
    secret_file = Path(__file__).resolve().parents[2] / ".dev_jwt_secret"
    if secret_file.exists():
        stored = secret_file.read_text(encoding="utf-8").strip()
        if stored:
            return stored

    generated = secrets.token_urlsafe(48)
    try:
        secret_file.write_text(generated, encoding="utf-8")
    except OSError:
        pass
    return generated


class Settings(BaseSettings):
    model_config = ConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Career Platform Gateway API"
    environment: str = os.getenv("ENVIRONMENT", "development")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./career_platform.db")
    jwt_secret: str = _load_or_create_jwt_secret()
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    cookie_secure: bool = (
        os.getenv("COOKIE_SECURE", "").lower() == "true"
        or os.getenv("ENVIRONMENT", "development").lower() == "production"
    )
    allowed_origin: str = os.getenv(
        "ALLOWED_ORIGIN",
        "http://localhost:5173,http://localhost:3000,http://localhost:80,http://localhost:8080",
    )

    # Microservice URLs
    resume_service_url: str = os.getenv("RESUME_SERVICE_URL", "http://localhost:8001")
    interview_service_url: str = os.getenv("INTERVIEW_SERVICE_URL", "http://localhost:8002")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")


settings = Settings()
