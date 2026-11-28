"""Tests for exact hash and fuzzy candidate duplicate detection."""

from backend.app.models.candidate import Candidate
from backend.app.schemas.profile import Identity
from backend.app.services.normalize.duplicates import (
    find_exact_duplicate_by_hash,
    find_fuzzy_duplicate,
    calculate_name_similarity,
)


def test_name_similarity_calculation():
    """Validates Levenshtein / ratio calculations."""
    assert calculate_name_similarity("Alex Johnson", "Alex Johnson") == 1.0
    assert calculate_name_similarity("Alexander Smith", "Alexander Smyth") > 0.90
    assert calculate_name_similarity("John Doe", "Jane Smith") < 0.50


def test_exact_hash_duplicate_detection(db_session):
    """Finds exact match when SHA-256 hash matches within the same job."""
    cand1 = Candidate(
        job_id=1,
        source_filename="resume_v1.pdf",
        stored_path="/dummy/path1.pdf",
        file_hash="hash_abc_123",
        status="done",
    )
    db_session.add(cand1)
    db_session.commit()
    db_session.refresh(cand1)

    dup_id = find_exact_duplicate_by_hash(db_session, job_id=1, file_hash="hash_abc_123", exclude_id=999)
    assert dup_id == cand1.id

    no_dup = find_exact_duplicate_by_hash(db_session, job_id=1, file_hash="different_hash")
    assert no_dup is None


def test_fuzzy_duplicate_by_email(db_session):
    """Identifies duplicate when emails match case-insensitively."""
    cand1 = Candidate(
        job_id=1,
        source_filename="cv1.pdf",
        stored_path="/dummy/1.pdf",
        file_hash="hash1",
        identity={"name": "Alice Wonderland", "email": "alice@company.com", "phone": "1234567890"},
        status="done",
    )
    db_session.add(cand1)
    db_session.commit()

    new_identity = Identity(
        name="A. Wonderland",
        email="ALICE@COMPANY.COM",  # Same email uppercase
        phone="9999999999",
    )
    dup = find_fuzzy_duplicate(db_session, job_id=1, identity=new_identity, current_candidate_id=999)
    assert dup == cand1.id


def test_fuzzy_duplicate_by_phone(db_session):
    """Identifies duplicate when normalized phone numbers match."""
    cand1 = Candidate(
        job_id=2,
        source_filename="cv_a.pdf",
        stored_path="/dummy/a.pdf",
        file_hash="hashA",
        identity={"name": "Bob Builder", "email": "bob1@gmail.com", "phone": "+1 (555) 019-2831"},
        status="done",
    )
    db_session.add(cand1)
    db_session.commit()

    new_identity = Identity(
        name="Robert Builder",
        email="bob_work@outlook.com",
        phone="555.019.2831",  # Same digits
    )
    dup = find_fuzzy_duplicate(db_session, job_id=2, identity=new_identity, current_candidate_id=999)
    assert dup == cand1.id
