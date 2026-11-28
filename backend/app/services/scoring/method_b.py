"""Method B: Semantic Embeddings with per-skill semantic matching."""

from typing import List, Tuple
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
from backend.app.services.scoring.embeddings import (
    encode_texts,
    cosine_similarity_score,
    compute_semantic_match,
)
from backend.app.services.explain.explainer import create_verified_explanation


def score_method_b(
    job: Job,
    candidate: Candidate,
    blind_mode: bool = True,
) -> Tuple[float, Subscores, KnockoutResult, List[RequirementExplanation], str]:
    """Computes Method B semantic embeddings score with per-skill semantic similarity."""
    identity = Identity.model_validate(candidate.identity or {})
    raw_profile = CandidateProfile.model_validate(candidate.profile or {})
    raw_text = candidate.raw_text or ""

    # Sanitize profile and check leakage if blind mode is on
    profile, _ = sanitize_profile_for_scoring(raw_profile, identity, blind_mode)

    # 1. Build profile text representation (strictly no identity fields)
    skills_text = ", ".join(profile.skills)
    exp_text = " ".join([f"{e.title or ''} {e.responsibilities_text or ''}" for e in profile.experience])
    edu_text = " ".join([f"{ed.degree or ''} in {ed.field or ''}" for ed in profile.education])
    proj_text = " ".join([f"{p.name}: {p.description or ''}" for p in profile.projects])
    profile_full_text = f"{skills_text}. {exp_text}. {edu_text}. {proj_text}".strip()

    job_skills_text = ", ".join(
        [s.get("name", "") for s in (job.must_have_skills or []) + (job.nice_to_have_skills or [])]
    )
    job_req_text = f"{job.title}. {job.description}. Required skills: {job_skills_text}."

    # 2. Overall Semantic Cosine Similarity
    overall_sim = 0.0
    if profile_full_text and job_req_text:
        vecs = encode_texts([job_req_text, profile_full_text])
        overall_sim = cosine_similarity_score(vecs[0], vecs[1])

    # 3. Per-skill semantic matching
    threshold = settings.SEMANTIC_SKILL_THRESHOLD
    candidate_phrases = profile.skills + [e.title for e in profile.experience if e.title]
    if not candidate_phrases:
        candidate_phrases = ["General experience"]

    explanations: List[RequirementExplanation] = []
    failed_knockouts: List[str] = []
    skill_sim_scores: List[float] = []

    for req in (job.must_have_skills or []):
        req_name = req.get("name", "")
        best_sim, best_match = compute_semantic_match(req_name, candidate_phrases)
        skill_sim_scores.append(best_sim)

        if best_sim >= threshold:
            status = "matched"
            ev = best_match if best_match in raw_text else None
        elif best_sim >= 0.50:
            status = "partial"
            ev = best_match if best_match in raw_text else None
        else:
            status = "missing"
            ev = None
            if req.get("importance", 5) == 5:
                failed_knockouts.append(f"Missing must-have skill: {req_name} (similarity {best_sim:.2f} < {threshold})")

        explanations.append(
            create_verified_explanation(
                requirement=f"Must-have skill: {req_name}",
                status=status,
                evidence_candidate=ev or req_name if best_sim >= threshold else None,
                source_field="skills",
                raw_cv_text=raw_text,
            )
        )

    for req in (job.nice_to_have_skills or []):
        req_name = req.get("name", "")
        best_sim, best_match = compute_semantic_match(req_name, candidate_phrases)
        skill_sim_scores.append(best_sim)

        status = "matched" if best_sim >= threshold else ("partial" if best_sim >= 0.50 else "missing")
        ev = best_match if best_sim >= 0.50 and best_match in raw_text else None

        explanations.append(
            create_verified_explanation(
                requirement=f"Nice-to-have skill: {req_name}",
                status=status,
                evidence_candidate=ev or req_name if best_sim >= threshold else None,
                source_field="skills",
                raw_cv_text=raw_text,
            )
        )

    skills_subscore = (
        round(sum(skill_sim_scores) / len(skill_sim_scores), 4)
        if skill_sim_scores
        else 1.0
    )

    # 4. Experience evaluation
    req_months = max(1.0, (job.required_years or 0.0) * 12)
    cand_months = profile.total_relevant_months or 0
    duration_ratio = max(0.0, min(1.0, cand_months / req_months))

    # Experience semantic relevance
    if exp_text and job.description:
        exp_vecs = encode_texts([job.description, exp_text])
        exp_semantic_sim = cosine_similarity_score(exp_vecs[0], exp_vecs[1])
    else:
        exp_semantic_sim = 0.5

    exp_subscore = round(duration_ratio * 0.70 + exp_semantic_sim * 0.30, 4)
    exp_status = "matched" if duration_ratio >= 1.0 else ("partial" if duration_ratio > 0.4 else "missing")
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

    # 5. Education evaluation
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

    # 6. Language evaluation
    cand_langs = {l.name.lower(): (l.level or "conversational").lower() for l in profile.languages}
    lang_matches = 0
    req_langs = job.required_languages or []
    for r_lang in req_langs:
        l_name = r_lang.get("name", "").lower()
        if l_name in cand_langs:
            lang_matches += 1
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

    # Weighted Total Score
    weights = job.weights or {"skills": 0.45, "experience": 0.30, "education": 0.15, "language": 0.10}
    w_skills = float(weights.get("skills", 0.45))
    w_exp = float(weights.get("experience", 0.30))
    w_edu = float(weights.get("education", 0.15))
    w_lang = float(weights.get("language", 0.10))

    total = round(
        skills_subscore * w_skills
        + exp_subscore * w_exp
        + edu_subscore * w_edu
        + lang_subscore * w_lang,
        4,
    )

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

    model_version = f"sentence-transformers-{settings.EMBEDDING_MODEL}"
    return total, subscores, knockout, explanations, model_version
