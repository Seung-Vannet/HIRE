"""Exact hash and fuzzy duplicate detection within a job."""

import difflib
import re
from typing import Optional
from sqlalchemy.orm import Session
from backend.app.models.candidate import Candidate
from backend.app.schemas.profile import Identity
from backend.app.core.logging import logger


def clean_phone_number(phone: Optional[str]) -> str:
    """Extracts only digits from phone string for robust comparison."""
    if not phone:
        return ""
    return re.sub(r"\D", "", phone)


def phones_match(p1: str, p2: str) -> bool:
    """Compares two cleaned phone digit strings, matching last 10 digits for country codes."""
    if not p1 or not p2:
        return False
    if len(p1) >= 10 and len(p2) >= 10:
        return p1[-10:] == p2[-10:]
    if len(p1) >= 7 and len(p2) >= 7:
        return p1 == p2
    return False


def calculate_name_similarity(name1: Optional[str], name2: Optional[str]) -> float:
    """Computes normalized similarity ratio between two names."""
    if not name1 or not name2:
        return 0.0
    n1 = re.sub(r"\s+", " ", name1.strip().lower())
    n2 = re.sub(r"\s+", " ", name2.strip().lower())
    if not n1 or not n2:
        return 0.0
    if n1 == n2:
        return 1.0
    return difflib.SequenceMatcher(None, n1, n2).ratio()


def find_exact_duplicate_by_hash(
    db: Session,
    job_id: int,
    file_hash: str,
    exclude_id: Optional[int] = None,
) -> Optional[int]:
    """Finds an existing candidate in the same job with the exact same file hash."""
    query = db.query(Candidate.id).filter(
        Candidate.job_id == job_id,
        Candidate.file_hash == file_hash,
    )
    if exclude_id is not None:
        query = query.filter(Candidate.id != exclude_id)
    match = query.first()
    return match[0] if match else None


def find_fuzzy_duplicate(
    db: Session,
    job_id: int,
    identity: Identity,
    current_candidate_id: int,
) -> Optional[int]:
    """Checks for fuzzy duplicates within the job: same email, same phone, or name similarity > 0.9."""
    if not identity:
        return None

    email = identity.email.strip().lower() if identity.email else None
    phone_clean = clean_phone_number(identity.phone)
    name = identity.name.strip() if identity.name else None

    # Query other candidates in the same job
    other_candidates = (
        db.query(Candidate.id, Candidate.identity)
        .filter(
            Candidate.job_id == job_id,
            Candidate.id != current_candidate_id,
            Candidate.identity.isnot(None),
        )
        .all()
    )

    for cand_id, other_id_json in other_candidates:
        if not other_id_json or not isinstance(other_id_json, dict):
            continue

        other_email = (other_id_json.get("email") or "").strip().lower()
        other_phone = clean_phone_number(other_id_json.get("phone"))
        other_name = (other_id_json.get("name") or "").strip()

        # 1. Exact email match
        if email and other_email and email == other_email:
            logger.info(
                f"Fuzzy duplicate found for candidate {current_candidate_id}: same email with candidate {cand_id}"
            )
            return cand_id

        # 2. Phone match
        if phone_clean and other_phone and phones_match(phone_clean, other_phone):
            logger.info(
                f"Fuzzy duplicate found for candidate {current_candidate_id}: same phone with candidate {cand_id}"
            )
            return cand_id

        # 3. Name similarity > 0.9 (only if both names are reasonably long)
        if name and other_name and len(name) >= 4 and len(other_name) >= 4:
            similarity = calculate_name_similarity(name, other_name)
            if similarity > 0.90:
                logger.info(
                    f"Fuzzy duplicate found for candidate {current_candidate_id}: name similarity {similarity:.2f} with candidate {cand_id}"
                )
                return cand_id

    return None
