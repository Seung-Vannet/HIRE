"""Score model."""

from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import relationship
from backend.app.db.session import Base


class Score(Base):
    """Scoring results for a candidate against a job."""

    __tablename__ = "scores"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(
        Integer,
        ForeignKey("candidates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_id = Column(
        Integer,
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    method = Column(String(10), nullable=False, index=True)  # A, B, C, D
    total = Column(Float, nullable=False)  # 0.0 - 1.0
    subscores = Column(JSON, default=dict, nullable=False)  # {skills, experience, education, language}
    knockout = Column(
        JSON,
        default=lambda: {"passed": True, "failed_requirements": []},
        nullable=False,
    )
    explanation = Column(JSON, default=list, nullable=False)
    blind_mode_used = Column(Boolean, default=True, nullable=False)
    model_version = Column(String(50), nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    candidate = relationship("Candidate", back_populates="scores")
    job = relationship("Job", back_populates="scores")
