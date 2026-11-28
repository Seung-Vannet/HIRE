"""HIRE (Human-guided Intelligent Recruitment Engine) FastAPI application main module."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.db.session import engine, SessionLocal
from backend.app.db.base import Base
from backend.app.db.seed import seed_skill_aliases
from backend.app.workers.job_runner import get_job_runner

from backend.app.api.auth import router as auth_router
from backend.app.api.jobs import router as jobs_router
from backend.app.api.candidates import router as candidates_router
from backend.app.api.scoring import router as scoring_router
from backend.app.api.audit import router as audit_router
from backend.app.api.admin import router as admin_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: initialize database tables, seed data, and manage worker thread pool."""
    logger.info("Initializing HIRE backend...")
    
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    # Ensure upload directory exists
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    
    # Seed skill aliases
    db = SessionLocal()
    try:
        seed_skill_aliases(db)
    finally:
        db.close()

    # Initialize job runner
    runner = get_job_runner()
    logger.info("HIRE backend initialized and ready.")

    yield

    # Teardown
    logger.info("Shutting down HIRE background workers...")
    runner.shutdown(wait=True)
    logger.info("HIRE backend shutdown complete.")


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Explainable, bulk CV-screening system for HR teams.",
    version="1.0.0",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers under /api
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(jobs_router, prefix=settings.API_V1_STR)
app.include_router(candidates_router, prefix=settings.API_V1_STR)
app.include_router(scoring_router, prefix=settings.API_V1_STR)
app.include_router(audit_router, prefix=settings.API_V1_STR)
app.include_router(admin_router, prefix=settings.API_V1_STR)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=True)
