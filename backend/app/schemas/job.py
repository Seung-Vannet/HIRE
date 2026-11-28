"""Job schemas and requirements definitions."""

from datetime import datetime
from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field, model_validator, ConfigDict


class SkillRequirement(BaseModel):
    """Skill requirement with 1-5 importance weighting."""
    name: str
    importance: int = Field(default=3, ge=1, le=5)


class LanguageRequirement(BaseModel):
    """Language requirement with minimum proficiency."""
    name: str
    min_level: str = "conversational"


class JobWeights(BaseModel):
    """Scoring component weights that must sum to 1.0 (with a small epsilon tolerance)."""
    skills: float = Field(default=0.45, ge=0.0, le=1.0)
    experience: float = Field(default=0.30, ge=0.0, le=1.0)
    education: float = Field(default=0.15, ge=0.0, le=1.0)
    language: float = Field(default=0.10, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_sum(self) -> "JobWeights":
        total = self.skills + self.experience + self.education + self.language
        if abs(total - 1.0) > 0.01:
            raise ValueError(f"Weights must sum to 1.0 (current sum: {total:.2f})")
        return self


class JobBase(BaseModel):
    """Shared base job attributes."""
    title: str
    description: str
    must_have_skills: List[SkillRequirement] = Field(default_factory=list)
    nice_to_have_skills: List[SkillRequirement] = Field(default_factory=list)
    required_years: float = Field(default=0.0, ge=0.0)
    education_level: Literal["any", "bachelor", "master", "phd"] = "any"
    required_languages: List[LanguageRequirement] = Field(default_factory=list)
    weights: JobWeights = Field(default_factory=JobWeights)
    blind_mode: bool = True


class JobCreate(JobBase):
    """Job creation schema."""
    pass


class JobUpdate(BaseModel):
    """Job partial update schema."""
    title: Optional[str] = None
    description: Optional[str] = None
    must_have_skills: Optional[List[SkillRequirement]] = None
    nice_to_have_skills: Optional[List[SkillRequirement]] = None
    required_years: Optional[float] = None
    education_level: Optional[Literal["any", "bachelor", "master", "phd"]] = None
    required_languages: Optional[List[LanguageRequirement]] = None
    weights: Optional[JobWeights] = None
    blind_mode: Optional[bool] = None


class JobOut(JobBase):
    """Job response schema with candidate counts."""
    id: int
    owner_id: int
    created_at: datetime
    candidate_count: Optional[int] = 0

    model_config = ConfigDict(from_attributes=True)


class JobParseDescriptionRequest(BaseModel):
    """Request payload to extract requirements from raw job description."""
    description: str


class JobParseDescriptionResponse(BaseModel):
    """Proposed requirements parsed from a job description."""
    title: Optional[str] = None
    must_have_skills: List[SkillRequirement] = Field(default_factory=list)
    nice_to_have_skills: List[SkillRequirement] = Field(default_factory=list)
    required_years: float = 0.0
    education_level: Literal["any", "bachelor", "master", "phd"] = "any"
    required_languages: List[LanguageRequirement] = Field(default_factory=list)
