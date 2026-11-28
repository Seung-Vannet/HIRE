"""Candidate response and update schemas."""

from datetime import datetime
from typing import Dict, List, Literal, Optional, Any
from pydantic import BaseModel, ConfigDict, Field
from backend.app.schemas.profile import CandidateProfile, Identity
from backend.app.schemas.score import ScoreOut


CandidateStatus = Literal[
    "queued",
    "extracting",
    "parsing",
    "scoring",
    "done",
    "needs_review",
    "failed",
]


class CandidateBase(BaseModel):
    """Base candidate fields."""
    job_id: int
    source_filename: str
    status: CandidateStatus = "queued"
    error_message: Optional[str] = None
    parse_confidence: float = 0.0
    duplicate_of: Optional[int] = None


class CandidateOut(CandidateBase):
    """Detailed candidate representation."""
    id: int
    identity: Identity
    profile: CandidateProfile
    raw_text: Optional[str] = None
    redacted_raw_text: Optional[str] = None
    created_at: datetime
    display_label: Optional[str] = None
    decision: Optional[str] = None  # new, shortlisted, interview, not_shortlisted
    decision_note: Optional[str] = None
    scores: List[ScoreOut] = Field(default_factory=list)
    is_blind: bool = False

    model_config = ConfigDict(from_attributes=True)


class CandidateListOut(BaseModel):
    """Candidate representation for list/table views."""
    id: int
    job_id: int
    source_filename: str
    status: CandidateStatus
    error_message: Optional[str] = None
    parse_confidence: float
    duplicate_of: Optional[int] = None
    display_label: str
    identity: Optional[Identity] = None  # None or redacted when blind mode is active
    profile: CandidateProfile
    created_at: datetime
    decision: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class CandidateProfileUpdate(BaseModel):
    """Schema for HR manual corrections to extracted profile."""
    identity: Optional[Identity] = None
    profile: Optional[CandidateProfile] = None


class FileProgressItem(BaseModel):
    """Per-file progress details."""
    id: int
    filename: str
    status: CandidateStatus
    error_message: Optional[str] = None
    duplicate_of: Optional[int] = None
    parse_confidence: float = 0.0


class UploadProgressResponse(BaseModel):
    """Overall job upload and processing progress."""
    job_id: int
    total_files: int
    counts: Dict[str, int]
    files: List[FileProgressItem]
