"""Normalization services."""

from backend.app.services.normalize.normalizer import (
    normalize_candidate_profile,
    normalize_skills,
)
from backend.app.services.normalize.dates import (
    parse_date_to_year_month,
    calculate_months_between,
    merge_overlapping_intervals,
    compute_total_merged_months,
)
from backend.app.services.normalize.duplicates import (
    find_exact_duplicate_by_hash,
    find_fuzzy_duplicate,
    calculate_name_similarity,
)

__all__ = [
    "normalize_candidate_profile",
    "normalize_skills",
    "parse_date_to_year_month",
    "calculate_months_between",
    "merge_overlapping_intervals",
    "compute_total_merged_months",
    "find_exact_duplicate_by_hash",
    "find_fuzzy_duplicate",
    "calculate_name_similarity",
]
