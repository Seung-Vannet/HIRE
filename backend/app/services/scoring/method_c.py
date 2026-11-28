"""Method C: Hybrid Scoring (Primary Method) with Knockout, Semantic Skills, and Role Relevance."""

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


def score_method_c(
    job: Job,
    candidate: Candidate,
    blind_mode: bool = True,
) -> Tuple[float, Subscores, KnockoutResult, List[RequirementExplanation], str]:
    """Computes Method C hybrid score combining knockouts, weighted semantic skills, role relevance, and rules."""
    identity = Identity.model_validate(candidate.identity or {})
    raw_profile = CandidateProfile.model_validate(candidate.profile or {})
    raw_text = candidate.raw_text or ""

    # 1. Blind mode sanitization & leakage check
    profile, _ = sanitize_profile_for_scoring(raw_profile, identity, blind_mode)

    explanations: List[RequirementExplanation] = []
    failed_knockouts: List[str] = []

    # 2. Skill Scoring (Weighted coverage with exact and semantic match)
    candidate_skills_lower = [s.lower().strip() for s in profile.skills]
    skill_match_candidates = profile.skills + [e.title for e in profile.experience if e.title]
    if not skill_match_candidates:
        skill_match_candidates = ["general technical experience"]

    threshold = settings.SEMANTIC_SKILL_THRESHOLD
    total_skill_weight = 0.0
    weighted_skill_score_sum = 0.0

    # Must-have skills
    for req in (job.must_have_skills or []):
        req_name = req.get("name", "").strip()
        importance = float(req.get("importance", 5))
        total_skill_weight += importance

        req_lower = req_name.lower()
        if req_lower in candidate_skills_lower:
            match_score = 1.0
            status = "matched"
            ev = next((s for s in profile.skills if s.lower() == req_lower), req_name)
        else:
            sim, best_str = compute_semantic_match(req_name, skill_match_candidates)
            if sim >= threshold:
                match_score = sim
                status = "matched"
                ev = best_str if best_str in raw_text else req_name
            elif sim >= 0.50:
                match_score = sim * 0.70
                status = "partial"
                ev = best_str if best_str in raw_text else None
            else:
                match_score = 0.0
                status = "missing"
                ev = None
                if importance == 5:
                    failed_knockouts.append(f"Missing must-have skill: {req_name}")

        weighted_skill_score_sum += match_score * importance
        explanations.append(
            create_verified_explanation(
                requirement=f"Must-have skill: {req_name} (importance {int(importance)})",
                status=status,
                evidence_candidate=ev if match_score >= 0.50 else None,
                source_field="skills",
                raw_cv_text=raw_text,
            )
        )

    # Nice-to-have skills
    for req in (job.nice_to_have_skills or []):
        req_name = req.get("name", "").strip()
        importance = float(req.get("importance", 3))
        total_skill_weight += importance

        req_lower = req_name.lower()
        if req_lower in candidate_skills_lower:
            match_score = 1.0
            status = "matched"
            ev = next((s for s in profile.skills if s.lower() == req_lower), req_name)
        else:
            sim, best_str = compute_semantic_match(req_name, skill_match_candidates)
            if sim >= threshold:
                match_score = sim
                status = "matched"
                ev = best_str if best_str in raw_text else req_name
            elif sim >= 0.50:
                match_score = sim * 0.70
                status = "partial"
                ev = best_str if best_str in raw_text else None
            else:
                match_score = 0.0
                status = "missing"
                ev = None

        weighted_skill_score_sum += match_score * importance
        explanations.append(
            create_verified_explanation(
                requirement=f"Nice-to-have skill: {req_name} (importance {int(importance)})",
                status=status,
                evidence_candidate=ev if match_score >= 0.50 else None,
                source_field="skills",
                raw_cv_text=raw_text,
            )
        )

    skills_subscore = (
        round(weighted_skill_score_sum / total_skill_weight, 4)
        if total_skill_weight > 0
        else 1.0
    )

    # 3. Experience Scoring (Relevant months based on role semantic similarity)
    req_months = max(1.0, (job.required_years or 0.0) * 12)
    job_target_text = f"{job.title} " + " ".join([s.get("name", "") for s in job.must_have_skills or []])

    total_weighted_relevant_months = 0.0
    for exp in profile.experience:
        exp_text = f"{exp.title or ''} {exp.responsibilities_text or ''}".strip()
        if not exp_text:
            continue

        # Compute role relevance similarity
        sim = 0.5
        try:
            vecs = encode_texts([job_target_text, exp_text])
            sim = cosine_similarity_score(vecs[0], vecs[1])
        except Exception:
            sim = 0.5

        role_months = exp.months or 0
        if sim >= settings.ROLE_RELEVANCE_THRESHOLD:
            # 100% relevant
            total_weighted_relevant_months += role_months
        elif sim >= 0.40:
            # Partially relevant
            total_weighted_relevant_months += role_months * 0.60
        else:
            # Minimally relevant
            total_weighted_relevant_months += role_months * 0.20

    exp_subscore = max(0.0, min(1.0, round(total_weighted_relevant_months / req_months, 4)))
    exp_status = "matched" if exp_subscore >= 1.0 else ("partial" if exp_subscore >= 0.40 else "missing")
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

    # 4. Education Scoring (Rule-based)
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

    # 5. Language Scoring (Rule-based)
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

    # 6. Weighted Total Score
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

    model_version = "hybrid-v1.0"
    return total, subscores, knockout, explanations, model_version
