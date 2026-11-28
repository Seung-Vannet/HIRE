"""Confidence scoring and validation for parsed CV profiles."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple
from backend.app.schemas.profile import CandidateProfile, Identity


def compute_parse_confidence(
    identity: Identity,
    profile: CandidateProfile,
) -> Tuple[float, List[str]]:
    """Calculates parse confidence score (0.0 to 1.0) and validation warnings."""
    score = 0.0
    issues: List[str] = []
    current_year = datetime.now(timezone.utc).year

    # 1. Identity completeness (30%)
    if identity.name and len(identity.name.strip()) > 2:
        score += 0.15
    else:
        issues.append("Missing or incomplete candidate name.")

    if identity.email or identity.phone:
        score += 0.15
    else:
        issues.append("Missing both email and phone contact info.")

    # 2. Profile completeness (70%)
    # Experience (25%)
    if profile.experience:
        score += 0.25
        for exp in profile.experience:
            if exp.start:
                try:
                    start_yr = int(exp.start[:4])
                    if start_yr > current_year:
                        issues.append(f"Experience start year {start_yr} is in the future.")
                        score -= 0.05
                    if exp.end and exp.end.lower() != "present":
                        end_yr = int(exp.end[:4])
                        if end_yr < start_yr:
                            issues.append(
                                f"Experience end date ({exp.end}) is before start date ({exp.start})."
                            )
                            score -= 0.05
                except ValueError:
                    issues.append(f"Invalid date format in experience: {exp.start}")
    else:
        issues.append("No experience records found.")

    # Education (20%)
    if profile.education:
        score += 0.20
        for edu in profile.education:
            if edu.start_year and edu.start_year > current_year:
                issues.append(f"Education start year {edu.start_year} is in the future.")
                score -= 0.05
            if edu.start_year and edu.end_year and edu.end_year < edu.start_year:
                issues.append(
                    f"Education end year ({edu.end_year}) is before start year ({edu.start_year})."
                )
                score -= 0.05
    else:
        issues.append("No education records found.")

    # Skills (15%)
    if profile.skills and len(profile.skills) >= 1:
        score += 0.15
    else:
        issues.append("No skills extracted.")

    # Languages (10%)
    if profile.languages and len(profile.languages) >= 1:
        score += 0.10
    else:
        issues.append("No languages extracted.")

    # Final clamp between 0.0 and 1.0
    final_score = max(0.0, min(1.0, round(score, 2)))
    return final_score, issues
