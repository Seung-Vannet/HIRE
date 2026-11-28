"""Requirement explanation generation and evidence verification."""

from typing import List, Optional
from backend.app.schemas.score import RequirementExplanation, RequirementStatus
from backend.app.services.parse.parser import verify_evidence_snippet
from backend.app.core.logging import logger


def create_verified_explanation(
    requirement: str,
    status: RequirementStatus,
    evidence_candidate: Optional[str],
    source_field: str,
    raw_cv_text: str,
) -> RequirementExplanation:
    """Creates a requirement explanation guaranteeing that any attached snippet exists in the CV text."""
    verified_snippet = verify_evidence_snippet(evidence_candidate, raw_cv_text)
    if evidence_candidate and not verified_snippet:
        logger.info(
            f"Evidence dropped for requirement '{requirement}': not found verbatim in CV."
        )

    return RequirementExplanation(
        requirement=requirement,
        status=status,
        evidence_snippet=verified_snippet,
        source_field=source_field,
    )
