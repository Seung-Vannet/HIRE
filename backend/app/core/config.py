"""Application configuration via pydantic-settings."""

import os
from pathlib import Path
from typing import List, Union
from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for HIRE (Human-guided Intelligent Recruitment Engine) backend."""

    PROJECT_NAME: str = "HIRE"
    API_V1_STR: str = "/api"
    SECRET_KEY: str = "change-this-in-production-cv-screener-super-secret-jwt-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # Database
    DATABASE_URL: str = "sqlite:///./cv_screener.db"

    # Storage
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    UPLOAD_DIR: Path = Path("./uploads")
    MAX_FILE_SIZE_MB: int = 10
    MAX_FILES_PER_UPLOAD: int = 300

    # Parsing & Confidence
    OCR_ENABLED: bool = False
    PARSE_CONFIDENCE_THRESHOLD: float = 0.60

    # LLM Settings
    LLM_PROVIDER: str = "mock"  # mock, openai, anthropic, gemini, generic_openai
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_BASE_URL: str = ""
    LLM_TEMPERATURE: float = 0.0

    # Worker Settings
    MAX_WORKER_THREADS: int = 4

    # Scoring & Embeddings Configuration
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    SEMANTIC_SKILL_THRESHOLD: float = 0.70
    ROLE_RELEVANCE_THRESHOLD: float = 0.60
    METHOD_D_ENABLED: bool = False

    # Retention
    DATA_RETENTION_DAYS: int = 90

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="allow",
    )


settings = Settings()
