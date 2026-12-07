import os
from celery import Celery

REDIS_URL = os.getenv("REDIS_URL", os.getenv("VALKEY_URL", "redis://localhost:6379/0"))

celery_app = Celery(
    "career_worker",
    broker=REDIS_URL,
    backend=REDIS_URL
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_routes={
        "services.worker.tasks.task_parse_resume": {"queue": "resumes"},
        "services.worker.tasks.task_analyze_jd": {"queue": "analyses"},
        "services.worker.tasks.task_export_resume": {"queue": "exports"},
        "services.worker.tasks.task_generate_summary": {"queue": "summaries"}
    }
)
