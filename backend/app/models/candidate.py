"""Candidate model."""

from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Float,
    DateTime,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import relationship
from backend.app.db.session import Base


class Candidate(Base):
    """Candidate profile extracted from an uploaded CV."""

    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(
        Integer,
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_filename = Column(String(255), nullable=False)
    stored_path = Column(String(512), nullable=False)
    file_hash = Column(String(64), nullable=False, index=True)

    # Status: queued, extracting, parsing, scoring, done, needs_review, failed
    status = Column(String(50), default="queued", nullable=False, index=True)
    error_message = Column(Text, nullable=True)
    raw_text = Column(Text, nullable=True)

    # Structured data
    identity = Column(
        JSON,
        default=lambda: {
            "name": None,
            "email": None,
            "phone": None,
            "location": None,
        },
        nullable=False,
    )
    profile = Column(
        JSON,
        default=lambda: {
            "education": [],
            "experience": [],
            "skills": [],
            "languages": [],
            "certificates": [],
            "projects": [],
            "total_relevant_months": 0,
            "evidence": {},
            "verified_by_hr": False,
        },
        nullable=False,
    )
    parse_confidence = Column(Float, default=0.0, nullable=False)

    # Duplication linking
    duplicate_of = Column(
        Integer,
        ForeignKey("candidates.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    job = relationship("Job", back_populates="candidates")
    scores = relationship(
        "Score",
        back_populates="candidate",
        cascade="all, delete-orphan",
    )
    decisions = relationship(
        "Decision",
        back_populates="candidate",
        cascade="all, delete-orphan",
    )
    duplicates = relationship(
        "Candidate",
        backref="original_candidate",
        remote_side=[id],
    )
