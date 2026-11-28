"""Scoring package export."""

from backend.app.services.scoring.method_a import score_method_a
from backend.app.services.scoring.method_b import score_method_b
from backend.app.services.scoring.method_c import score_method_c
from backend.app.services.scoring.method_d import score_method_d
from backend.app.services.scoring.engine import (
    score_candidate_with_method,
    score_all_candidates_for_job,
)
from backend.app.services.scoring.anonymize import (
    redact_text_identity,
    check_identity_leakage,
    sanitize_profile_for_scoring,
)
from backend.app.services.scoring.embeddings import (
    encode_texts,
    cosine_similarity_score,
    compute_semantic_match,
)

__all__ = [
    "score_method_a",
    "score_method_b",
    "score_method_c",
    "score_method_d",
    "score_candidate_with_method",
    "score_all_candidates_for_job",
    "redact_text_identity",
    "check_identity_leakage",
    "sanitize_profile_for_scoring",
    "encode_texts",
    "cosine_similarity_score",
    "compute_semantic_match",
]
