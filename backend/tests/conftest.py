"""Pytest test configuration, database fixtures, and sample data."""

import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Set test environment variables before importing app
os.environ["DATABASE_URL"] = "sqlite:///./test_cv_screener.db"
os.environ["LLM_PROVIDER"] = "mock"
os.environ["TESTING"] = "1"
os.environ["SECRET_KEY"] = "test-secret-key-cv-screener-super-secure-key-32bytes"

from backend.app.db.session import Base, get_db, engine
from backend.app.db.seed import seed_skill_aliases
from backend.app.main import app
from backend.app.core.security import create_access_token, hash_password
from backend.app.models.user import User
from backend.app.workers.job_runner import reset_job_runner

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def clean_db():
    """Provides a fresh database for each test, ensuring background threads see committed data."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    seed_skill_aliases(db)
    db.close()
    reset_job_runner()
    yield
    reset_job_runner()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session():
    """Yields a database session for direct test operations."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client():
    """FastAPI TestClient using the test engine."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def test_admin_user(db_session) -> User:
    """Creates a seeded HR admin user in the test database."""
    user = User(
        email="hr_admin@company.com",
        password_hash=hash_password("SecurePassword123!"),
        role="hr_admin",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def auth_headers(test_admin_user: User) -> dict:
    """Returns valid Authorization Bearer headers for test_admin_user."""
    token = create_access_token(subject=test_admin_user.id, role=test_admin_user.role)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def golden_cv_text() -> str:
    """Realistic golden sample CV for senior software engineer."""
    return """
Alex Johnson
Email: alex.johnson@example.com
Phone: +1 (555) 234-5678
Location: San Francisco, CA

SUMMARY
Senior Software Engineer with 6+ years of experience building scalable backend services.

EDUCATION
Bachelor of Science in Computer Science, Stanford University (2014 - 2018)

EXPERIENCE
Lead Backend Engineer, Acme Cloud Corp
2021-01 to Present
- Architected microservices with Python, FastAPI, and PostgreSQL.
- Reduced API latency by 40% utilizing Redis caching and async query optimizations.
- Orchestrated container deployments on AWS using Docker and Kubernetes.

Software Engineer, Beta Fintech
2018-06 to 2020-12
- Developed financial transaction pipelines using Python, SQL, and Docker.
- Maintained 99.9% uptime for core ledger APIs.

SKILLS
Python, FastAPI, SQL, PostgreSQL, Docker, Kubernetes, AWS, Git, CI/CD, Linux

LANGUAGES
English (Native), French (Conversational)

PROJECTS
Open Source Async Framework: High performance networking library with 1000+ GitHub stars.
"""
