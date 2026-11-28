"""Administrative, health check, and system configuration endpoints."""

from datetime import datetime, timezone
from fastapi import APIRouter
from backend.app.core.config import settings

router = APIRouter(tags=["admin"])


@router.get(
    "/health",
    summary="Application health check",
)
def health_check():
    """Returns application health status and current UTC server time."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "project": settings.PROJECT_NAME,
    }


@router.get(
    "/config",
    summary="Get non-secret application configuration",
)
def get_public_config():
    """Returns public system settings (no secrets/keys exposed)."""
    return {
        "project_name": settings.PROJECT_NAME,
        "llm_provider": settings.LLM_PROVIDER,
        "llm_model": settings.LLM_MODEL,
        "is_external_llm": settings.LLM_PROVIDER.lower() not in ["mock", ""],
        "max_file_size_mb": settings.MAX_FILE_SIZE_MB,
        "max_files_per_upload": settings.MAX_FILES_PER_UPLOAD,
        "ocr_enabled": settings.OCR_ENABLED,
        "parse_confidence_threshold": settings.PARSE_CONFIDENCE_THRESHOLD,
        "data_retention_days": settings.DATA_RETENTION_DAYS,
    }
