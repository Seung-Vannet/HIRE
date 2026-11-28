"""Candidate profile and identity schemas."""

from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field


class Identity(BaseModel):
    """Candidate personal identity data kept strictly separate from the profile."""
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    raw_evidence: Optional[str] = None


class EducationItem(BaseModel):
    """Education history entry."""
    degree: Optional[str] = None
    field: Optional[str] = None
    institution: Optional[str] = None
    start_year: Optional[int] = None
    end_year: Optional[int] = None
    evidence: Optional[str] = None


class ExperienceItem(BaseModel):
    """Professional experience entry."""
    title: Optional[str] = None
    employer: Optional[str] = None
    start: Optional[str] = None  # YYYY-MM or YYYY
    end: Optional[str] = None    # YYYY-MM, YYYY, or "present"
    months: int = 0              # Computed by normalization code, not LLM
    responsibilities_text: Optional[str] = None
    evidence: Optional[str] = None


class LanguageItem(BaseModel):
    """Language proficiency entry."""
    name: str
    level: Optional[str] = "conversational"  # e.g., native, fluent, professional, conversational, basic
    evidence: Optional[str] = None


class ProjectItem(BaseModel):
    """Project portfolio entry."""
    name: str
    description: Optional[str] = None
    evidence: Optional[str] = None


class CandidateProfile(BaseModel):
    """Structured candidate profile used for scoring (strictly contains NO identity fields)."""
    education: List[EducationItem] = Field(default_factory=list)
    experience: List[ExperienceItem] = Field(default_factory=list)
    skills: List[str] = Field(default_factory=list)
    languages: List[LanguageItem] = Field(default_factory=list)
    certificates: List[str] = Field(default_factory=list)
    projects: List[ProjectItem] = Field(default_factory=list)
    total_relevant_months: int = 0
    evidence: Dict[str, Any] = Field(default_factory=dict)
    verified_by_hr: bool = False
