"""Tests for Stage 2: Scoring methods A, B, C, D, explanations, rescore, and ranking."""

import pytest
from backend.app.models.job import Job
from backend.app.models.candidate import Candidate
from backend.app.models.score import Score
from backend.app.schemas.profile import (
    CandidateProfile,
    Identity,
    EducationItem,
    ExperienceItem,
    LanguageItem,
)
from backend.app.services.scoring.method_a import score_method_a
from backend.app.services.scoring.method_b import score_method_b
from backend.app.services.scoring.method_c import score_method_c
from backend.app.services.scoring.method_d import score_method_d
from backend.app.services.scoring.anonymize import check_identity_leakage, sanitize_profile_for_scoring
from backend.app.services.explain.explainer import create_verified_explanation


@pytest.fixture
def sample_job(db_session, test_admin_user) -> Job:
    """Fixture creating a standardized job posting for scoring tests."""
    job = Job(
        owner_id=test_admin_user.id,
        title="Senior Python Backend Developer",
        description="We are seeking an experienced Backend Developer skilled in Python, FastAPI, and PostgreSQL. Must design scalable microservices and Docker containers.",
        must_have_skills=[
            {"name": "Python", "importance": 5},
            {"name": "FastAPI", "importance": 4},
        ],
        nice_to_have_skills=[
            {"name": "Docker", "importance": 3},
            {"name": "PostgreSQL", "importance": 3},
        ],
        required_years=3.0,
        education_level="bachelor",
        required_languages=[{"name": "English", "min_level": "fluent"}],
        weights={"skills": 0.45, "experience": 0.30, "education": 0.15, "language": 0.10},
        blind_mode=True,
    )
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)
    return job


@pytest.fixture
def strong_candidate(db_session, sample_job) -> Candidate:
    """Strong candidate matching all requirements."""
    raw_text = """
    Alice Walker
    Email: alice.walker@tech.org
    Phone: +1 (555) 012-3456
    Location: Boston, MA

    EDUCATION
    Bachelor of Science in Computer Science, MIT (2014 - 2018)

    EXPERIENCE
    Senior Backend Engineer at TechCorp (2019-01 to Present)
    - Architected microservices with Python, FastAPI, and PostgreSQL.
    - Containerized deployments using Docker and Kubernetes.

    SKILLS
    Python, FastAPI, Docker, PostgreSQL, Linux, Git

    LANGUAGES
    English (Native), Spanish (Basic)
    """
    cand = Candidate(
        job_id=sample_job.id,
        source_filename="alice_walker.pdf",
        stored_path="/dummy/alice.pdf",
        file_hash="hash_alice_123",
        status="done",
        raw_text=raw_text,
        identity={
            "name": "Alice Walker",
            "email": "alice.walker@tech.org",
            "phone": "+1 (555) 012-3456",
            "location": "Boston, MA",
        },
        profile={
            "education": [
                {
                    "degree": "Bachelor",
                    "field": "Computer Science",
                    "institution": "MIT",
                    "start_year": 2014,
                    "end_year": 2018,
                    "evidence": "Bachelor of Science in Computer Science, MIT (2014 - 2018)",
                }
            ],
            "experience": [
                {
                    "title": "Senior Backend Engineer",
                    "employer": "TechCorp",
                    "start": "2019-01",
                    "end": "2023-01",
                    "months": 48,
                    "responsibilities_text": "Architected microservices with Python, FastAPI, and PostgreSQL.",
                    "evidence": "Senior Backend Engineer at TechCorp (2019-01 to Present)",
                }
            ],
            "skills": ["python", "fastapi", "docker", "postgresql", "linux", "git"],
            "languages": [{"name": "English", "level": "native", "evidence": "English (Native)"}],
            "certificates": [],
            "projects": [],
            "total_relevant_months": 48,
            "evidence": {},
            "verified_by_hr": False,
        },
        parse_confidence=0.95,
    )
    db_session.add(cand)
    db_session.commit()
    db_session.refresh(cand)
    return cand


@pytest.fixture
def weak_candidate(db_session, sample_job) -> Candidate:
    """Candidate missing must-have Python skill and missing required degree (fails knockout)."""
    raw_text = """
    Bob Roberts
    Email: bob.roberts@finance.com
    Phone: 555-987-6543
    Location: Chicago, IL

    EDUCATION
    High School Diploma, Central High (2018)

    EXPERIENCE
    Sales Associate at RetailStore (2020-01 to 2021-01)
    - Managed inventory and customer relations.

    SKILLS
    Excel, Sales, Customer Service

    LANGUAGES
    English (Conversational)
    """
    cand = Candidate(
        job_id=sample_job.id,
        source_filename="bob_roberts.pdf",
        stored_path="/dummy/bob.pdf",
        file_hash="hash_bob_456",
        status="done",
        raw_text=raw_text,
        identity={
            "name": "Bob Roberts",
            "email": "bob.roberts@finance.com",
            "phone": "555-987-6543",
            "location": "Chicago, IL",
        },
        profile={
            "education": [{"degree": "High School", "field": "General", "start_year": 2014, "end_year": 2018}],
            "experience": [
                {
                    "title": "Sales Associate",
                    "employer": "RetailStore",
                    "start": "2020-01",
                    "end": "2021-01",
                    "months": 12,
                    "responsibilities_text": "Managed inventory.",
                    "evidence": "Sales Associate at RetailStore (2020-01 to 2021-01)",
                }
            ],
            "skills": ["excel", "sales", "customer service"],
            "languages": [{"name": "English", "level": "conversational", "evidence": "English (Conversational)"}],
            "certificates": [],
            "projects": [],
            "total_relevant_months": 12,
            "evidence": {},
            "verified_by_hr": False,
        },
        parse_confidence=0.75,
    )
    db_session.add(cand)
    db_session.commit()
    db_session.refresh(cand)
    return cand


def test_method_a_keyword_baseline(sample_job, strong_candidate):
    """Method A computes TF-IDF similarity and keyword coverage."""
    total, subscores, knockout, explanations, model_ver = score_method_a(
        job=sample_job,
        candidate=strong_candidate,
        blind_mode=True,
    )
    assert total > 0.30
    assert subscores.skills >= 0.80
    assert subscores.experience >= 1.0  # 48 months > 36 months required
    assert subscores.education == 1.0
    assert subscores.language == 1.0
    assert knockout.passed is True
    assert len(explanations) > 0
    assert "tfidf" in model_ver.lower()


def test_method_b_embeddings(sample_job, strong_candidate):
    """Method B computes semantic similarity and per-skill semantic match."""
    total, subscores, knockout, explanations, model_ver = score_method_b(
        job=sample_job,
        candidate=strong_candidate,
        blind_mode=True,
    )
    assert 0.0 <= total <= 1.0
    assert subscores.skills > 0.60
    assert knockout.passed is True
    assert any("skill" in e.requirement.lower() for e in explanations)


def test_method_c_hybrid_strong_candidate(sample_job, strong_candidate):
    """Method C rewards candidate meeting requirements with high score and passing knockout."""
    total, subscores, knockout, explanations, model_ver = score_method_c(
        job=sample_job,
        candidate=strong_candidate,
        blind_mode=True,
    )
    assert total >= 0.85
    assert subscores.skills == 1.0
    assert subscores.experience == 1.0
    assert subscores.education == 1.0
    assert subscores.language == 1.0
    assert knockout.passed is True
    assert len(knockout.failed_requirements) == 0


def test_method_c_hybrid_weak_candidate_knockout(sample_job, weak_candidate):
    """Method C flags candidate failing must-have skills and education as knockout.passed=False."""
    total, subscores, knockout, explanations, model_ver = score_method_c(
        job=sample_job,
        candidate=weak_candidate,
        blind_mode=True,
    )
    assert knockout.passed is False
    assert any("Python" in r for r in knockout.failed_requirements)
    assert any("education" in r.lower() for r in knockout.failed_requirements)
    assert total < 0.40


def test_method_d_llm_judge_flag(sample_job, strong_candidate):
    """Method D requires force_enable or METHOD_D_ENABLED=True."""
    # When disabled, raises HTTPException
    from fastapi import HTTPException
    with pytest.raises(HTTPException):
        score_method_d(sample_job, strong_candidate, blind_mode=True, force_enable=False)

    # When enabled, evaluates via LLM judge
    total, subscores, knockout, explanations, model_ver = score_method_d(
        sample_job, strong_candidate, blind_mode=True, force_enable=True
    )
    assert 0.0 <= total <= 1.0
    assert knockout.passed is True
    assert "llm-judge" in model_ver


def test_blind_mode_leakage_detection():
    """Validates that candidate identity values leaked inside profile trigger warnings."""
    identity = Identity(name="Bruce Wayne", email="bruce@wayne.corp", phone="555-123-4567")
    leaked_profile = CandidateProfile(
        experience=[
            ExperienceItem(
                title="CTO",
                responsibilities_text="Led development. Contact Bruce Wayne at bruce@wayne.corp.",
            )
        ]
    )
    leakages = check_identity_leakage(leaked_profile, identity)
    assert len(leakages) >= 2
    assert any("email" in l.lower() for l in leakages)
    assert any("name" in l.lower() for l in leakages)

    # Sanitize cleans leaked data
    sanitized, _ = sanitize_profile_for_scoring(leaked_profile, identity, blind_mode=True)
    assert "[REDACTED_NAME]" in sanitized.experience[0].responsibilities_text
    assert "[REDACTED_EMAIL]" in sanitized.experience[0].responsibilities_text


def test_evidence_verified_strictly():
    """create_verified_explanation ensures non-existent snippets are dropped."""
    raw_cv = "I am an expert in Python programming."
    # Real snippet
    e1 = create_verified_explanation("Python", "matched", "Python programming", "skills", raw_cv)
    assert e1.evidence_snippet == "Python programming"

    # Fabricated snippet
    e2 = create_verified_explanation("C++", "matched", "10 years in C++ and CUDA", "skills", raw_cv)
    assert e2.evidence_snippet is None  # Dropped!


def test_rescore_api_endpoint(client, auth_headers, sample_job, strong_candidate, weak_candidate):
    """POST /api/jobs/{id}/rescore computes scores without re-parsing files."""
    res = client.post(
        f"/api/jobs/{sample_job.id}/rescore",
        json={"methods": ["A", "B", "C"], "blind_mode": True},
        headers=auth_headers,
    )
    assert res.status_code == 200
    data = res.json()
    assert data["job_id"] == sample_job.id
    assert data["scores_updated"] >= 6  # 2 candidates * 3 methods


def test_ranking_api_endpoint(client, auth_headers, sample_job, strong_candidate, weak_candidate):
    """GET /api/jobs/{id}/ranking returns ordered candidates with passers ahead of knockout failures."""
    # Score candidates first
    client.post(
        f"/api/jobs/{sample_job.id}/rescore",
        json={"methods": ["C"], "blind_mode": True},
        headers=auth_headers,
    )

    # 1. Blind Mode Ranking (Default)
    rank_res = client.get(
        f"/api/jobs/{sample_job.id}/ranking?method=C&blind=true",
        headers=auth_headers,
    )
    assert rank_res.status_code == 200
    rank_data = rank_res.json()
    assert rank_data["total_candidates"] == 2
    assert rank_data["knockout_pass_count"] == 1
    assert rank_data["knockout_fail_count"] == 1

    rankings = rank_data["rankings"]
    # Strong candidate passes knockout, ranks #1
    assert rankings[0]["candidate_id"] == strong_candidate.id
    assert rankings[0]["rank"] == 1
    assert rankings[0]["display_label"] == f"Candidate #{strong_candidate.id}"
    assert rankings[0]["identity"] is None  # Blind!
    assert rankings[0]["knockout"]["passed"] is True
    assert "Python" in rankings[0]["matched_skills"]

    # Weak candidate failed knockout, ranks #2
    assert rankings[1]["candidate_id"] == weak_candidate.id
    assert rankings[1]["rank"] == 2
    assert rankings[1]["knockout"]["passed"] is False

    # 2. Unmasked Ranking (blind=false)
    unmasked_res = client.get(
        f"/api/jobs/{sample_job.id}/ranking?method=C&blind=false",
        headers=auth_headers,
    )
    assert unmasked_res.status_code == 200
    unmasked_rankings = unmasked_res.json()["rankings"]
    assert unmasked_rankings[0]["display_label"] == "Alice Walker"
    assert unmasked_rankings[0]["identity"]["email"] == "alice.walker@tech.org"
