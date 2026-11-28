"""Scoring schemas."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, ConfigDict


ScoreMethod = Literal["A", "B", "C", "D"]
RequirementStatus = Literal["matched", "partial", "missing"]


class RequirementExplanation(BaseModel):
    """Detailed evidence-backed explanation for a single job requirement."""
    requirement: str
    status: RequirementStatus
    evidence_snippet: Optional[str] = None
    source_field: Optional[str] = None


class KnockoutResult(BaseModel):
    """Knockout condition evaluation."""
    passed: bool = True
    failed_requirements: List[str] = Field(default_factory=list)


class Subscores(BaseModel):
    """Sub-scores per criteria category."""
    skills: float = 0.0
    experience: float = 0.0
    education: float = 0.0
    language: float = 0.0


class ScoreOut(BaseModel):
    """Complete score record schema."""
    id: int
    candidate_id: int
    job_id: int
    method: ScoreMethod
    total: float
    subscores: Subscores
    knockout: KnockoutResult
    explanation: List[RequirementExplanation] = Field(default_factory=list)
    blind_mode_used: bool = True
    model_version: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RescoreRequest(BaseModel):
    """Request schema for rescoring candidates without re-parsing."""
    methods: List[ScoreMethod] = Field(default_factory=lambda: ["C"])
    blind_mode: Optional[bool] = None


class RankedCandidateItem(BaseModel):
    """Candidate entry in the ranked shortlist table."""
    rank: int
    candidate_id: int
    display_label: str
    identity: Optional[Dict[str, Any]] = None
    total_score: float
    subscores: Subscores
    knockout: KnockoutResult
    matched_skills: List[str] = Field(default_factory=list)
    missing_must_haves: List[str] = Field(default_factory=list)
    parse_confidence: float
    decision: str = "new"
    duplicate_of: Optional[int] = None
    status: str
    method: ScoreMethod
    model_version: str
    explanation: List[RequirementExplanation] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class RankingResponse(BaseModel):
    """Response containing ranked candidates and scoring metadata."""
    job_id: int
    job_title: str
    method: ScoreMethod
    blind_mode: bool
    total_candidates: int
    knockout_pass_count: int
    knockout_fail_count: int
    rankings: List[RankedCandidateItem]

