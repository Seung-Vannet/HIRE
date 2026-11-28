"""Decision model."""

from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
)
from sqlalchemy.orm import relationship
from backend.app.db.session import Base


class Decision(Base):
    """HR recruitment decision for a candidate."""

    __tablename__ = "decisions"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(
        Integer,
        ForeignKey("candidates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Status: new, shortlisted, interview, not_shortlisted
    status = Column(String(50), default="new", nullable=False)
    note = Column(Text, default="", nullable=False)
    decided_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    decided_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    candidate = relationship("Candidate", back_populates="decisions")
    decider = relationship("User")
