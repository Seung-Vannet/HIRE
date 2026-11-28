"""Data normalization service for skills, titles, and experience intervals."""

import re
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from backend.app.models.skill_alias import SkillAlias
from backend.app.schemas.profile import CandidateProfile
from backend.app.services.normalize.dates import (
    parse_date_to_year_month,
    calculate_months_between,
    compute_total_merged_months,
)
from backend.app.db.seed import SEED_SKILL_ALIASES
from backend.app.core.logging import logger


def get_skill_alias_map(db: Optional[Session] = None) -> Dict[str, str]:
    """Retrieves skill alias dictionary from database with fallback to seed data."""
    if db:
        try:
            records = db.query(SkillAlias).all()
            if records:
                return {r.alias.lower().strip(): r.canonical.lower().strip() for r in records}
        except Exception as e:
            logger.warning(f"Could not load skill aliases from DB: {e}")
    return {k.lower().strip(): v.lower().strip() for k, v in SEED_SKILL_ALIASES.items()}


def normalize_skill(skill: str, alias_map: Dict[str, str]) -> str:
    """Normalizes a single skill string (lowercase, trim, alias lookup)."""
    clean = re.sub(r"\s+", " ", skill.strip().lower())
    return alias_map.get(clean, clean)


def normalize_skills(skills: List[str], alias_map: Dict[str, str]) -> List[str]:
    """Normalizes, maps to canonical aliases, and deduplicates a list of skills."""
    seen = set()
    normalized = []
    for s in skills:
        norm = normalize_skill(s, alias_map)
        if norm and norm not in seen:
            seen.add(norm)
            normalized.append(norm)
    return normalized


def normalize_candidate_profile(
    profile: CandidateProfile,
    db: Optional[Session] = None,
) -> CandidateProfile:
    """Applies normalization to skills and calculates experience durations with overlap merging."""
    alias_map = get_skill_alias_map(db)

    # 1. Normalize skills
    profile.skills = normalize_skills(profile.skills, alias_map)

    # 2. Compute individual experience months and build intervals for merging
    valid_intervals: List[Tuple[Tuple[int, int], Tuple[int, int]]] = []
    for exp in profile.experience:
        start_pt = parse_date_to_year_month(exp.start, is_end=False)
        end_pt = parse_date_to_year_month(exp.end, is_end=True)

        if start_pt and end_pt:
            exp.months = calculate_months_between(start_pt, end_pt)
            if exp.months > 0:
                valid_intervals.append((start_pt, end_pt))
        else:
            exp.months = 0

    # 3. Compute non-overlapping total relevant months
    profile.total_relevant_months = compute_total_merged_months(valid_intervals)

    return profile
