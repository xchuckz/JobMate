import os
import sys
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from .config import settings
from .database import Base, engine, SessionLocal
from .seed import seed_database
from .routers import auth, applications, dashboard, jobs, questions, resumes, interviews, ops

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Ensure tables exist and seed initial data
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield
    # Shutdown logic if any

app = FastAPI(
    title="Career Platform Gateway API",
    description="Unified API gateway for Resume Tailoring, Job Analysis, AI Mock Interviews, and Application Tracking",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan
)

# CORS Configuration
origins = [o.strip() for o in settings.allowed_origin.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Routers under /api/v1 (Section 6 API requirements)
API_V1_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_V1_PREFIX)
app.include_router(applications.router, prefix=API_V1_PREFIX)
app.include_router(dashboard.router, prefix=API_V1_PREFIX)
app.include_router(jobs.router, prefix=API_V1_PREFIX)
app.include_router(questions.router, prefix=API_V1_PREFIX)
app.include_router(resumes.router, prefix=API_V1_PREFIX)
app.include_router(interviews.router, prefix=API_V1_PREFIX)
app.include_router(ops.router)  # /healthz, /readyz, /metrics

@app.get("/")
def root():
    return {
        "service": "Career Platform Gateway API",
        "version": "1.0.0",
        "status": "operational",
        "docs": "/api/docs"
    }
