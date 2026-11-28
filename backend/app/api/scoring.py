"""Scoring and ranked candidate list endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from backend.app.core.logging import logger
from backend.app.db.session import get_db
from backend.app.models.job import Job
from backend.app.models.candidate import Candidate
from backend.app.models.score import Score
from backend.app.models.decision import Decision
from backend.app.models.user import User
from backend.app.schemas.score import (
    RescoreRequest,
    RankingResponse,
    RankedCandidateItem,
    Subscores,
    KnockoutResult,
    RequirementExplanation,
    ScoreMethod,
)
from backend.app.schemas.profile import CandidateProfile, Identity
from backend.app.services.scoring.engine import (
    score_all_candidates_for_job,
    score_candidate_with_method,
)
from backend.app.services.audit.audit_service import log_audit_event
from backend.app.api.deps import get_current_admin

router = APIRouter(tags=["scoring"])


@router.post(
    "/jobs/{job_id}/rescore",
    summary="Rescore candidates without re-parsing files",
)
def rescore_job(
    job_id: int,
    req: RescoreRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Recomputes candidate scores with selected methods after weight or requirement modifications."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found",
        )

    blind_mode = job.blind_mode if req.blind_mode is None else req.blind_mode
    updated_count = score_all_candidates_for_job(
        db=db,
        job_id=job_id,
        methods=req.methods,
        blind_mode=blind_mode,
    )

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="RESCORE_JOB",
        entity_type="job",
        entity_id=job_id,
        new_value={
            "methods": req.methods,
            "blind_mode": blind_mode,
            "scores_updated": updated_count,
        },
    )

    return {
        "job_id": job_id,
        "methods": req.methods,
        "blind_mode": blind_mode,
        "scores_updated": updated_count,
    }


@router.get(
    "/jobs/{job_id}/ranking",
    response_model=RankingResponse,
    summary="Get ranked candidates for a job by scoring method",
)
def get_job_ranking(
    job_id: int,
    method: ScoreMethod = Query("C", description="Scoring method: A, B, C, or D"),
    blind: Optional[bool] = Query(None, description="Blind mode override"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Returns explainable ranked candidate list. Knockout passers rank first, sorted by total score descending."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found",
        )

    is_blind = job.blind_mode if blind is None else blind
    method_upper = method.upper().strip()

    # Retrieve all valid candidates for this job
    candidates = (
        db.query(Candidate)
        .filter(
            Candidate.job_id == job_id,
            Candidate.status.in_(["done", "needs_review"]),
        )
        .all()
    )

    ranked_items = []
    knockout_pass_count = 0
    knockout_fail_count = 0

    for cand in candidates:
        # Check or compute score record
        score_rec = (
            db.query(Score)
            .filter(
                Score.candidate_id == cand.id,
                Score.job_id == job_id,
                Score.method == method_upper,
            )
            .first()
        )
        if not score_rec:
            # On-the-fly score computation if not yet scored
            score_rec = score_candidate_with_method(
                db=db,
                job=job,
                candidate=cand,
                method=method_upper,
                blind_mode=is_blind,
            )

        # Get latest decision
        latest_dec = (
            db.query(Decision.status)
            .filter(Decision.candidate_id == cand.id)
            .order_by(Decision.id.desc())
            .first()
        )
        dec_status = latest_dec[0] if latest_dec else "new"

        # Determine display label & identity masking
        cand_identity = cand.identity or {}
        if is_blind and dec_status not in ["shortlisted", "interview"]:
            display_label = f"Candidate #{cand.id}"
            identity_out = None
        else:
            name = cand_identity.get("name")
            display_label = name.strip() if name and name.strip() else f"Candidate #{cand.id}"
            identity_out = cand_identity

        # Profile details
        prof = CandidateProfile.model_validate(cand.profile or {})
        cand_skills_lower = [s.lower() for s in prof.skills]

        # Matched skills
        req_skills = (job.must_have_skills or []) + (job.nice_to_have_skills or [])
        matched_skills = [
            rs["name"]
            for rs in req_skills
            if any(rs["name"].lower() in cs for cs in cand_skills_lower)
        ]

        # Knockout & missing must-haves
        ko_data = score_rec.knockout or {"passed": True, "failed_requirements": []}
        ko_passed = bool(ko_data.get("passed", True))
        if ko_passed:
            knockout_pass_count += 1
        else:
            knockout_fail_count += 1

        missing_must_haves = [
            req["name"]
            for req in (job.must_have_skills or [])
            if not any(req["name"].lower() in cs for cs in cand_skills_lower)
        ]

        ranked_items.append(
            {
                "candidate_id": cand.id,
                "display_label": display_label,
                "identity": identity_out,
                "total_score": round(score_rec.total, 4),
                "subscores": Subscores.model_validate(score_rec.subscores or {}),
                "knockout": KnockoutResult.model_validate(ko_data),
                "matched_skills": matched_skills,
                "missing_must_haves": missing_must_haves,
                "parse_confidence": cand.parse_confidence,
                "decision": dec_status,
                "duplicate_of": cand.duplicate_of,
                "status": cand.status,
                "method": score_rec.method,
                "model_version": score_rec.model_version,
                "explanation": [
                    RequirementExplanation.model_validate(exp)
                    for exp in (score_rec.explanation or [])
                ],
            }
        )

    # Sort: knockout passers first, then total score descending
    ranked_items.sort(
        key=lambda x: (1 if x["knockout"].passed else 0, x["total_score"]),
        reverse=True,
    )

    # Assign rank 1, 2, 3...
    final_rankings = []
    for rank_idx, item in enumerate(ranked_items, start=1):
        item["rank"] = rank_idx
        final_rankings.append(RankedCandidateItem.model_validate(item))

    return RankingResponse(
        job_id=job.id,
        job_title=job.title,
        method=method_upper,
        blind_mode=is_blind,
        total_candidates=len(final_rankings),
        knockout_pass_count=knockout_pass_count,
        knockout_fail_count=knockout_fail_count,
        rankings=final_rankings,
    )
