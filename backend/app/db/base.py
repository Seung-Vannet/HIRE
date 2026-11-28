"""SQLAlchemy Base and model registry."""

from backend.app.db.session import Base
from backend.app.models.user import User
from backend.app.models.job import Job
from backend.app.models.candidate import Candidate
from backend.app.models.score import Score
from backend.app.models.decision import Decision
from backend.app.models.audit_log import AuditLog
from backend.app.models.skill_alias import SkillAlias

__all__ = [
    "Base",
    "User",
    "Job",
    "Candidate",
    "Score",
    "Decision",
    "AuditLog",
    "SkillAlias",
]
