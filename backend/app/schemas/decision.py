"""Recruitment decision schemas."""

from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict


DecisionStatus = Literal["new", "shortlisted", "interview", "not_shortlisted"]


class DecisionCreate(BaseModel):
    """Schema for submitting an HR candidate decision."""
    status: DecisionStatus
    note: Optional[str] = ""


class DecisionOut(BaseModel):
    """Decision output schema."""
    id: int
    candidate_id: int
    status: DecisionStatus
    note: str
    decided_by: int
    decided_at: datetime

    model_config = ConfigDict(from_attributes=True)
