"""Skill alias model."""

from sqlalchemy import Column, String
from backend.app.db.session import Base


class SkillAlias(Base):
    """Mapping from informal skill abbreviations or variants to canonical forms."""

    __tablename__ = "skill_aliases"

    alias = Column(String(100), primary_key=True, index=True)
    canonical = Column(String(100), nullable=False, index=True)
