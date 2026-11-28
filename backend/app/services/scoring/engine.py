"""Unified Scoring Engine orchestrating Methods A, B, C, D and DB persistence."""

from typing import List, Optional
from sqlalchemy.orm import Session
from backend.app.models.job import Job
from backend.app.models.candidate import Candidate
from backend.app.models.score import Score
from backend.app.services.scoring.method_a import score_method_a
from backend.app.services.scoring.method_b import score_method_b
from backend.app.services.scoring.method_c import score_method_c
from backend.app.services.scoring.method_d import score_method_d
from backend.app.core.logging import logger


def score_candidate_with_method(
    db: Session,
    job: Job,
    candidate: Candidate,
    method: str,
    blind_mode: bool = True,
) -> Score:
    """Scores a single candidate using the chosen method and persists the result."""
    method_upper = method.upper().strip()

    if method_upper == "A":
        total, subscores, knockout, explanations, model_ver = score_method_a(
            job, candidate, blind_mode
        )
    elif method_upper == "B":
        total, subscores, knockout, explanations, model_ver = score_method_b(
            job, candidate, blind_mode
        )
    elif method_upper == "C":
        total, subscores, knockout, explanations, model_ver = score_method_c(
            job, candidate, blind_mode
        )
    elif method_upper == "D":
        total, subscores, knockout, explanations, model_ver = score_method_d(
            job, candidate, blind_mode
        )
    else:
        raise ValueError(f"Unknown scoring method: {method}")

    # Check for existing score record for this method
    existing_score = (
        db.query(Score)
        .filter(
            Score.candidate_id == candidate.id,
            Score.job_id == job.id,
            Score.method == method_upper,
        )
        .first()
    )

    if existing_score:
        existing_score.total = total
        existing_score.subscores = subscores.model_dump()
        existing_score.knockout = knockout.model_dump()
        existing_score.explanation = [e.model_dump() for e in explanations]
        existing_score.blind_mode_used = blind_mode
        existing_score.model_version = model_ver
        score_record = existing_score
    else:
        score_record = Score(
            candidate_id=candidate.id,
            job_id=job.id,
            method=method_upper,
            total=total,
            subscores=subscores.model_dump(),
            knockout=knockout.model_dump(),
            explanation=[e.model_dump() for e in explanations],
            blind_mode_used=blind_mode,
            model_version=model_ver,
        )
        db.add(score_record)

    db.commit()
    db.refresh(score_record)
    logger.info(
        f"Scored candidate {candidate.id} with Method {method_upper}: total={total:.4f}, knockout={knockout.passed}"
    )
    return score_record


def score_all_candidates_for_job(
    db: Session,
    job_id: int,
    methods: Optional[List[str]] = None,
    blind_mode: Optional[bool] = None,
) -> int:
    """Batch computes scores for all candidate profiles associated with a job."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise ValueError(f"Job {job_id} not found")

    if methods is None:
        methods = ["C"]
    if blind_mode is None:
        blind_mode = job.blind_mode

    candidates = (
        db.query(Candidate)
        .filter(
            Candidate.job_id == job_id,
            Candidate.status.in_(["done", "needs_review"]),
        )
        .all()
    )

    score_count = 0
    for cand in candidates:
        for m in methods:
            try:
                score_candidate_with_method(
                    db=db,
                    job=job,
                    candidate=cand,
                    method=m,
                    blind_mode=blind_mode,
                )
                score_count += 1
            except Exception as e:
                logger.error(
                    f"Error scoring candidate {cand.id} with Method {m}: {e}"
                )

    return score_count
