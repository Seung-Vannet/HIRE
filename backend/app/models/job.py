"""Job model."""

from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import relationship
from backend.app.db.session import Base


class Job(Base):
    """Job vacancy model containing requirements and scoring weights."""

    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)

    # Requirements
    must_have_skills = Column(JSON, default=list, nullable=False)  # [{name, importance 1-5}]
    nice_to_have_skills = Column(JSON, default=list, nullable=False)  # [{name, importance 1-5}]
    required_years = Column(Float, default=0.0, nullable=False)
    education_level = Column(String(50), default="any", nullable=False)  # any, bachelor, master, phd
    required_languages = Column(JSON, default=list, nullable=False)  # [{name, min_level}]

    # Scoring configuration
    weights = Column(
        JSON,
        default=lambda: {
            "skills": 0.45,
            "experience": 0.30,
            "education": 0.15,
            "language": 0.10,
        },
        nullable=False,
    )
    blind_mode = Column(Boolean, default=True, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    owner = relationship("User", back_populates="jobs")
    candidates = relationship(
        "Candidate",
        back_populates="job",
        cascade="all, delete-orphan",
    )
    scores = relationship(
        "Score",
        back_populates="job",
        cascade="all, delete-orphan",
    )
