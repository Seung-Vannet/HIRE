"""Method D: LLM Judge behind config flag with fixed rubric and JSON validation."""

from typing import List, Tuple
from fastapi import HTTPException, status
from backend.app.models.job import Job
from backend.app.models.candidate import Candidate
from backend.app.schemas.score import (
    Subscores,
    KnockoutResult,
    RequirementExplanation,
)
from backend.app.schemas.profile import CandidateProfile, Identity
from backend.app.core.config import settings
from backend.app.services.scoring.anonymize import sanitize_profile_for_scoring
from backend.app.llm import get_llm_provider
from backend.app.services.explain.explainer import create_verified_explanation


def score_method_d(
    job: Job,
    candidate: Candidate,
    blind_mode: bool = True,
    force_enable: bool = False,
) -> Tuple[float, Subscores, KnockoutResult, List[RequirementExplanation], str]:
    """Computes Method D LLM Judge evaluation against fixed rubric. Protected behind config flag."""
    if not settings.METHOD_D_ENABLED and not force_enable:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Method D (LLM Judge) is currently disabled by system configuration.",
        )

    identity = Identity.model_validate(candidate.identity or {})
    raw_profile = CandidateProfile.model_validate(candidate.profile or {})
    raw_text = candidate.raw_text or ""

    profile, _ = sanitize_profile_for_scoring(raw_profile, identity, blind_mode)

    llm = get_llm_provider()
    anonymized_dict = profile.model_dump()

    job_req_dict = {
        "title": job.title,
        "description": job.description,
        "must_have_skills": job.must_have_skills,
        "nice_to_have_skills": job.nice_to_have_skills,
        "required_years": job.required_years,
        "education_level": job.education_level,
        "required_languages": job.required_languages,
    }

    judge_result = llm.judge_candidate(anonymized_dict, job_req_dict)
    raw_subscores = judge_result.get("subscores") or {}

    subscores = Subscores(
        skills=max(0.0, min(1.0, float(raw_subscores.get("skills", 0.5)))),
        experience=max(0.0, min(1.0, float(raw_subscores.get("experience", 0.5)))),
        education=max(0.0, min(1.0, float(raw_subscores.get("education", 0.5)))),
        language=max(0.0, min(1.0, float(raw_subscores.get("language", 0.5)))),
    )

    # Weighted Total
    weights = job.weights or {"skills": 0.45, "experience": 0.30, "education": 0.15, "language": 0.10}
    total = round(
        subscores.skills * float(weights.get("skills", 0.45))
        + subscores.experience * float(weights.get("experience", 0.30))
        + subscores.education * float(weights.get("education", 0.15))
        + subscores.language * float(weights.get("language", 0.10)),
        4,
    )

    reasons = judge_result.get("reasons", "LLM rubric evaluation.")
    ev = judge_result.get("evidence")

    explanations = [
        create_verified_explanation(
            requirement=f"LLM Judge Rubric Evaluation ({job.title})",
            status="matched" if total >= 0.70 else ("partial" if total >= 0.40 else "missing"),
            evidence_candidate=ev,
            source_field="overall_rubric",
            raw_cv_text=raw_text,
        )
    ]

    failed_knockouts = []
    if subscores.skills < 0.30:
        failed_knockouts.append("LLM Judge identified severe skills deficiency.")

    knockout = KnockoutResult(
        passed=len(failed_knockouts) == 0,
        failed_requirements=failed_knockouts,
    )

    model_version = f"llm-judge-{llm.model_name}"
    return total, subscores, knockout, explanations, model_version
