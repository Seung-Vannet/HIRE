"""Tests for date parsing, duration calculation, interval overlap merging, and skill normalization."""

from backend.app.services.normalize.dates import (
    parse_date_to_year_month,
    calculate_months_between,
    merge_overlapping_intervals,
    compute_total_merged_months,
)
from backend.app.services.normalize.normalizer import (
    normalize_skill,
    normalize_skills,
    normalize_candidate_profile,
)
from backend.app.schemas.profile import CandidateProfile, ExperienceItem


def test_parse_date_to_year_month():
    """Validates date format parsing into (year, month) tuples."""
    assert parse_date_to_year_month("2020-01") == (2020, 1)
    assert parse_date_to_year_month("2021/11") == (2021, 11)
    assert parse_date_to_year_month("2019", is_end=False) == (2019, 1)
    assert parse_date_to_year_month("2019", is_end=True) == (2019, 12)
    assert parse_date_to_year_month("Jan 2022") == (2022, 1)
    assert parse_date_to_year_month("October 2023") == (2023, 10)


def test_calculate_months_between():
    """Calculates inclusive duration in months."""
    # Jan 2020 to Jan 2020 = 1 month
    assert calculate_months_between((2020, 1), (2020, 1)) == 1
    # Jan 2020 to Dec 2020 = 12 months
    assert calculate_months_between((2020, 1), (2020, 12)) == 12
    # Jan 2020 to Jan 2021 = 13 months
    assert calculate_months_between((2020, 1), (2021, 1)) == 13
    # End before start = 0
    assert calculate_months_between((2021, 1), (2020, 1)) == 0


def test_overlapping_date_merging():
    """Validates that concurrent job roles are merged and not double-counted."""
    # Role A: 2020-01 to 2021-01 (13 months)
    # Role B: 2020-06 to 2021-06 (13 months)
    # Overlapping interval should merge to 2020-01 to 2021-06 = 18 months (not 26!)
    intervals = [
        ((2020, 1), (2021, 1)),
        ((2020, 6), (2021, 6)),
    ]
    merged = merge_overlapping_intervals(intervals)
    assert len(merged) == 1
    assert merged[0] == ((2020, 1), (2021, 6))

    total_months = compute_total_merged_months(intervals)
    assert total_months == 18


def test_contiguous_date_merging():
    """Validates that contiguous back-to-back jobs are merged correctly."""
    # Job 1: 2020-01 to 2020-06 (6 months)
    # Job 2: 2020-07 to 2020-12 (6 months)
    # Should merge into 2020-01 to 2020-12 (12 months)
    intervals = [
        ((2020, 1), (2020, 6)),
        ((2020, 7), (2020, 12)),
    ]
    total_months = compute_total_merged_months(intervals)
    assert total_months == 12


def test_disjoint_date_intervals():
    """Validates non-overlapping intervals are summed without merging."""
    # 2018 (12 months) + 2021 (12 months) = 24 months
    intervals = [
        ((2018, 1), (2018, 12)),
        ((2021, 1), (2021, 12)),
    ]
    total_months = compute_total_merged_months(intervals)
    assert total_months == 24


def test_skill_alias_mapping():
    """Validates skill alias resolution and deduplication."""
    alias_map = {
        "ml": "machine learning",
        "js": "javascript",
        "power bi": "powerbi",
        "py": "python",
    }
    raw_skills = ["ML", "Machine Learning", "js", "JavaScript", "POWER BI", "Python", "py"]
    normalized = normalize_skills(raw_skills, alias_map)
    assert normalized == ["machine learning", "javascript", "powerbi", "python"]


def test_candidate_profile_normalization():
    """Validates total_relevant_months computation on full CandidateProfile."""
    profile = CandidateProfile(
        experience=[
            ExperienceItem(
                title="Frontend Dev",
                employer="Company A",
                start="2020-01",
                end="2020-12",
            ),
            ExperienceItem(
                title="Fullstack Dev",
                employer="Company B",
                start="2020-06",
                end="2021-06",
            ),
        ],
        skills=["ML", "Python", "js"],
    )
    norm_profile = normalize_candidate_profile(profile)
    assert norm_profile.total_relevant_months == 18
    assert "machine learning" in norm_profile.skills
    assert "javascript" in norm_profile.skills
