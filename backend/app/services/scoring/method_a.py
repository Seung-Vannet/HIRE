"""Method A: Keyword Baseline using TF-IDF Cosine Similarity."""

from typing import Any, Dict, List, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from backend.app.models.job import Job
from backend.app.models.candidate import Candidate
from backend.app.schemas.score import (
    ScoreOut,
    Subscores,
    KnockoutResult,
    RequirementExplanation,
)
from backend.app.schemas.profile import CandidateProfile, Identity
from backend.app.services.scoring.anonymize import (
    redact_text_identity,
    sanitize_profile_for_scoring,
)
from backend.app.services.explain.explainer import create_verified_explanation


def score_method_a(
    job: Job,
    candidate: Candidate,
    blind_mode: bool = True,
) -> Tuple[float, Subscores, KnockoutResult, List[RequirementExplanation], str]:
    """Computes Method A keyword baseline score using TF-IDF cosine similarity."""
    identity = Identity.model_validate(candidate.identity or {})
    profile = CandidateProfile.model_validate(candidate.profile or {})
    raw_text = candidate.raw_text or ""

    # Anonymize text for blind mode
    eval_text = redact_text_identity(raw_text, identity) if blind_mode else raw_text

    # 1. Build text representations
    job_skills_text = " ".join(
        [s.get("name", "") for s in (job.must_have_skills or []) + (job.nice_to_have_skills or [])]
    )
    job_full_text = f"{job.title} {job.description} {job_skills_text}"

    # 2. Overall TF-IDF Cosine Similarity
    total_score = 0.0
    if eval_text.strip() and job_full_text.strip():
        try:
            vectorizer = TfidfVectorizer(stop_words="english")
            tfidf_matrix = vectorizer.fit_transform([job_full_text, eval_text])
            sim = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            total_score = max(0.0, min(1.0, round(float(sim), 4)))
        except ValueError:
            total_score = 0.0

    # 3. Sub-scores computation
    # Skills keyword coverage
    all_req_skills = (job.must_have_skills or []) + (job.nice_to_have_skills or [])
    matched_skills_count = 0
    candidate_skills_lower = [s.lower() for s in profile.skills]
    cv_text_lower = eval_text.lower()

    explanations: List[RequirementExplanation] = []
    failed_knockouts: List[str] = []

    for req in job.must_have_skills or []:
        req_name = req.get("name", "")
        req_lower = req_name.lower().strip()
        is_matched = req_lower in candidate_skills_lower or req_lower in cv_text_lower

        if is_matched:
            matched_skills_count += 1
            # Find evidence snippet in raw_text
            snippet = None
            for s in profile.skills:
                if req_lower in s.lower():
                    snippet = s
                    break
            explanations.append(
                create_verified_explanation(
                    requirement=f"Must-have skill: {req_name}",
                    status="matched",
                    evidence_candidate=snippet or req_name,
                    source_field="skills",
                    raw_cv_text=raw_text,
                )
            )
        else:
            explanations.append(
                create_verified_explanation(
                    requirement=f"Must-have skill: {req_name}",
                    status="missing",
                    evidence_candidate=None,
                    source_field="skills",
                    raw_cv_text=raw_text,
                )
            )
            if req.get("importance", 5) == 5:
                failed_knockouts.append(f"Missing must-have skill: {req_name}")

    for req in job.nice_to_have_skills or []:
        req_name = req.get("name", "")
        req_lower = req_name.lower().strip()
        is_matched = req_lower in candidate_skills_lower or req_lower in cv_text_lower
        if is_matched:
            matched_skills_count += 1
            explanations.append(
                create_verified_explanation(
                    requirement=f"Nice-to-have skill: {req_name}",
                    status="matched",
                    evidence_candidate=req_name,
                    source_field="skills",
                    raw_cv_text=raw_text,
                )
            )
        else:
            explanations.append(
                create_verified_explanation(
                    requirement=f"Nice-to-have skill: {req_name}",
                    status="missing",
                    evidence_candidate=None,
                    source_field="skills",
                    raw_cv_text=raw_text,
                )
            )

    skills_subscore = (
        round(matched_skills_count / len(all_req_skills), 4)
        if all_req_skills
        else 1.0
    )

    # Experience subscore (ratio of relevant months to required months)
    req_months = max(1.0, (job.required_years or 0.0) * 12)
    cand_months = profile.total_relevant_months or 0
    exp_subscore = max(0.0, min(1.0, round(cand_months / req_months, 4)))

    exp_status = "matched" if cand_months >= req_months else ("partial" if cand_months > 0 else "missing")
    exp_evidence = profile.experience[0].evidence if profile.experience else None
    explanations.append(
        create_verified_explanation(
            requirement=f"Experience: {job.required_years} years ({int(req_months)} months)",
            status=exp_status,
            evidence_candidate=exp_evidence,
            source_field="experience",
            raw_cv_text=raw_text,
        )
    )

    # Education evaluation
    edu_levels = {"any": 0, "bachelor": 1, "master": 2, "phd": 3}
    req_edu_val = edu_levels.get(job.education_level.lower(), 0)
    cand_max_edu = 0
    edu_evidence = None
    for edu in profile.education:
        deg_lower = (edu.degree or "").lower()
        if "phd" in deg_lower or "doctor" in deg_lower:
            cand_max_edu = max(cand_max_edu, 3)
            edu_evidence = edu.evidence
        elif "master" in deg_lower or "msc" in deg_lower or "ms" in deg_lower:
            cand_max_edu = max(cand_max_edu, 2)
            edu_evidence = edu.evidence or edu_evidence
        elif "bachelor" in deg_lower or "bs" in deg_lower or "bsc" in deg_lower:
            cand_max_edu = max(cand_max_edu, 1)
            edu_evidence = edu.evidence or edu_evidence

    if cand_max_edu >= req_edu_val:
        edu_subscore = 1.0
        edu_status = "matched"
    elif cand_max_edu == req_edu_val - 1 and req_edu_val > 1:
        edu_subscore = 0.70
        edu_status = "partial"
    else:
        edu_subscore = 0.40 if cand_max_edu > 0 else 0.0
        edu_status = "missing"
        if req_edu_val > 0 and cand_max_edu == 0:
            failed_knockouts.append(f"Minimum education level not met ({job.education_level})")

    explanations.append(
        create_verified_explanation(
            requirement=f"Education: {job.education_level.title()}",
            status=edu_status,
            evidence_candidate=edu_evidence,
            source_field="education",
            raw_cv_text=raw_text,
        )
    )

    # Language evaluation
    cand_langs = {l.name.lower(): (l.level or "conversational").lower() for l in profile.languages}
    lang_matches = 0
    req_langs = job.required_languages or []
    for r_lang in req_langs:
        l_name = r_lang.get("name", "").lower()
        if l_name in cand_langs:
            lang_matches += 1
            # Find evidence
            ev_snippet = next((l.evidence for l in profile.languages if l.name.lower() == l_name), l_name)
            explanations.append(
                create_verified_explanation(
                    requirement=f"Language: {r_lang.get('name')}",
                    status="matched",
                    evidence_candidate=ev_snippet,
                    source_field="languages",
                    raw_cv_text=raw_text,
                )
            )
        else:
            explanations.append(
                create_verified_explanation(
                    requirement=f"Language: {r_lang.get('name')}",
                    status="missing",
                    evidence_candidate=None,
                    source_field="languages",
                    raw_cv_text=raw_text,
                )
            )
            failed_knockouts.append(f"Missing required language: {r_lang.get('name')}")

    lang_subscore = round(lang_matches / len(req_langs), 4) if req_langs else 1.0

    subscores = Subscores(
        skills=skills_subscore,
        experience=exp_subscore,
        education=edu_subscore,
        language=lang_subscore,
    )
    knockout = KnockoutResult(
        passed=len(failed_knockouts) == 0,
        failed_requirements=failed_knockouts,
    )

    model_version = "tfidf-keyword-baseline-v1.0"
    return total_score, subscores, knockout, explanations, model_version
