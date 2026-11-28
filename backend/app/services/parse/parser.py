"""Profile parsing service using LLM Provider with evidence verification."""

import re
from typing import Any, Dict, List, Optional, Tuple
from backend.app.llm.base import LLMProvider
from backend.app.schemas.profile import (
    CandidateProfile,
    Identity,
    EducationItem,
    ExperienceItem,
    LanguageItem,
    ProjectItem,
)
from backend.app.services.parse.confidence import compute_parse_confidence
from backend.app.core.logging import logger


def normalize_whitespace(text: str) -> str:
    """Collapses multiple whitespace characters and newlines for robust matching."""
    return re.sub(r"\s+", " ", text).strip().lower()


def verify_evidence_snippet(snippet: Optional[str], raw_text: str) -> Optional[str]:
    """Verifies that the evidence snippet actually exists verbatim or near-verbatim in raw CV text.
    
    Drops and returns None if the snippet is not found.
    """
    if not snippet or not snippet.strip():
        return None

    norm_snippet = normalize_whitespace(snippet)
    norm_raw = normalize_whitespace(raw_text)

    # Check direct substring
    if norm_snippet in norm_raw:
        return snippet.strip()

    # Check first 40 chars of snippet if long
    if len(norm_snippet) > 40 and norm_snippet[:40] in norm_raw:
        return snippet.strip()

    logger.warning(
        f"Evidence snippet verification failed. Snippet dropped: '{snippet[:60]}...'"
    )
    return None


class CVParserService:
    """Orchestrates LLM parsing, strict identity separation, and evidence verification."""

    def __init__(self, llm_provider: LLMProvider):
        self.llm_provider = llm_provider

    def parse(
        self,
        raw_text: str,
    ) -> Tuple[Identity, CandidateProfile, float, List[str]]:
        """Parses raw text into Identity and CandidateProfile, verifying evidence."""
        raw_result = self.llm_provider.parse_cv_text(raw_text)

        # 1. Separate identity data
        raw_identity = raw_result.get("identity") or {}
        identity = Identity(
            name=raw_identity.get("name"),
            email=raw_identity.get("email"),
            phone=raw_identity.get("phone"),
            location=raw_identity.get("location"),
            raw_evidence=verify_evidence_snippet(
                raw_identity.get("raw_evidence"),
                raw_text,
            ),
        )

        # 2. Extract profile data (must NOT contain identity fields)
        raw_profile = raw_result.get("profile") or {}

        # Education
        education_list = []
        for item in raw_profile.get("education", []):
            if isinstance(item, dict):
                ev = verify_evidence_snippet(item.get("evidence"), raw_text)
                education_list.append(
                    EducationItem(
                        degree=item.get("degree"),
                        field=item.get("field"),
                        institution=item.get("institution"),
                        start_year=item.get("start_year"),
                        end_year=item.get("end_year"),
                        evidence=ev,
                    )
                )

        # Experience
        experience_list = []
        for item in raw_profile.get("experience", []):
            if isinstance(item, dict):
                ev = verify_evidence_snippet(item.get("evidence"), raw_text)
                experience_list.append(
                    ExperienceItem(
                        title=item.get("title"),
                        employer=item.get("employer"),
                        start=item.get("start"),
                        end=item.get("end"),
                        months=0,  # Computed in normalization step
                        responsibilities_text=item.get("responsibilities_text"),
                        evidence=ev,
                    )
                )

        # Skills
        skills_raw = raw_profile.get("skills", [])
        clean_skills = []
        for s in skills_raw:
            if isinstance(s, str) and s.strip():
                clean_skills.append(s.strip())
            elif isinstance(s, dict) and s.get("name"):
                clean_skills.append(str(s["name"]).strip())

        # Languages
        languages_list = []
        for item in raw_profile.get("languages", []):
            if isinstance(item, dict) and item.get("name"):
                ev = verify_evidence_snippet(item.get("evidence"), raw_text)
                languages_list.append(
                    LanguageItem(
                        name=item["name"],
                        level=item.get("level", "conversational"),
                        evidence=ev,
                    )
                )
            elif isinstance(item, str):
                languages_list.append(LanguageItem(name=item))

        # Certificates
        certs_raw = raw_profile.get("certificates", [])
        certificates = [
            c if isinstance(c, str) else str(c.get("name", ""))
            for c in certs_raw
            if c
        ]

        # Projects
        projects_list = []
        for item in raw_profile.get("projects", []):
            if isinstance(item, dict) and item.get("name"):
                ev = verify_evidence_snippet(item.get("evidence"), raw_text)
                projects_list.append(
                    ProjectItem(
                        name=item["name"],
                        description=item.get("description"),
                        evidence=ev,
                    )
                )

        profile = CandidateProfile(
            education=education_list,
            experience=experience_list,
            skills=clean_skills,
            languages=languages_list,
            certificates=certificates,
            projects=projects_list,
            total_relevant_months=0,
            evidence={},
            verified_by_hr=False,
        )

        # 3. Compute parse confidence & validation issues
        confidence, issues = compute_parse_confidence(identity, profile)

        return identity, profile, confidence, issues
