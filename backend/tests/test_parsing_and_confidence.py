"""Tests for CV parsing, evidence snippet verification, and confidence calculation."""

from backend.app.llm.mock import MockProvider
from backend.app.services.parse.parser import (
    CVParserService,
    verify_evidence_snippet,
)
from backend.app.services.parse.confidence import compute_parse_confidence
from backend.app.schemas.profile import CandidateProfile, Identity, ExperienceItem


def test_parsing_golden_sample_cv(golden_cv_text):
    """Parses golden sample CV and verifies identity separation and field extraction."""
    provider = MockProvider()
    service = CVParserService(provider)

    identity, profile, confidence, issues = service.parse(golden_cv_text)

    # 1. Identity checks
    assert identity.name == "Alex Johnson"
    assert identity.email == "alex.johnson@example.com"
    assert "555" in (identity.phone or "")

    # 2. Profile checks (must NOT contain identity fields)
    assert len(profile.education) >= 1
    assert len(profile.experience) >= 1
    assert len(profile.skills) >= 3
    assert any("python" in s.lower() for s in profile.skills)

    # 3. Confidence score
    assert confidence >= 0.70
    assert len(issues) == 0 or confidence >= 0.70


def test_evidence_snippet_verification():
    """Validates that real snippets are accepted while fabricated snippets are dropped."""
    raw_text = "Experienced Senior Python Engineer with 8 years in distributed systems."

    # Snippet that exists in the text
    valid_snippet = "Experienced Senior Python Engineer"
    verified = verify_evidence_snippet(valid_snippet, raw_text)
    assert verified == valid_snippet

    # Snippet that does NOT exist (hallucinated / fabricated)
    fabricated_snippet = "Master of Science in Astrophysics from MIT"
    dropped = verify_evidence_snippet(fabricated_snippet, raw_text)
    assert dropped is None


def test_parse_confidence_penalties_on_future_and_reversed_dates():
    """Validates confidence penalties on invalid or future dates."""
    identity = Identity(name="Jane Doe", email="jane@example.com")
    profile = CandidateProfile(
        experience=[
            ExperienceItem(
                title="Engineer",
                start="2099-01",  # Future date!
                end="2098-01",    # Reversed date!
            )
        ]
    )
    conf, issues = compute_parse_confidence(identity, profile)
    assert any("future" in i.lower() for i in issues)
    assert any("before start" in i.lower() for i in issues)
    assert conf < 0.60
