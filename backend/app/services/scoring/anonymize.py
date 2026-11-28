"""Blind mode anonymization, text redaction, and identity leakage verification."""

import copy
import re
from typing import Any, Dict, List, Tuple
from backend.app.schemas.profile import CandidateProfile, Identity
from backend.app.core.logging import logger

GENDER_HONORIFICS_PATTERN = re.compile(
    r"\b(mr|mrs|ms|miss|sir|madam)\b\.?|\b(he/him|she/her|they/them|he|she|him|his|her)\b",
    re.IGNORECASE,
)
EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
)
PHONE_PATTERN = re.compile(
    r"(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}"
)


def redact_text_identity(raw_text: str, identity: Identity) -> str:
    """Redacts known candidate identity data and regex patterns from text."""
    if not raw_text:
        return ""

    text = raw_text

    # 1. Redact known email
    if identity.email and len(identity.email.strip()) > 3:
        text = re.sub(re.escape(identity.email.strip()), "[REDACTED_EMAIL]", text, flags=re.IGNORECASE)

    # 2. Redact known phone
    if identity.phone and len(identity.phone.strip()) > 5:
        text = re.sub(re.escape(identity.phone.strip()), "[REDACTED_PHONE]", text, flags=re.IGNORECASE)

    # 3. Redact known location
    if identity.location and len(identity.location.strip()) > 2:
        text = re.sub(re.escape(identity.location.strip()), "[REDACTED_LOCATION]", text, flags=re.IGNORECASE)

    # 4. Redact candidate name and multi-word parts (if len >= 3)
    if identity.name and len(identity.name.strip()) > 2:
        full_name = identity.name.strip()
        text = re.sub(re.escape(full_name), "[REDACTED_NAME]", text, flags=re.IGNORECASE)
        # Also redact individual name parts if length >= 4 (to avoid redacting tiny common words)
        for part in full_name.split():
            if len(part) >= 4 and part.lower() not in ["developer", "engineer", "lead", "senior", "manager"]:
                text = re.sub(rf"\b{re.escape(part)}\b", "[REDACTED_NAME]", text, flags=re.IGNORECASE)

    # 5. Generic patterns
    text = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", text)
    text = PHONE_PATTERN.sub("[REDACTED_PHONE]", text)
    text = GENDER_HONORIFICS_PATTERN.sub("[REDACTED_GENDER]", text)

    return text


def _extract_all_strings_from_object(obj: Any) -> List[str]:
    """Recursively collects all text string values from a nested profile data structure."""
    strings = []
    if isinstance(obj, str):
        strings.append(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            strings.extend(_extract_all_strings_from_object(v))
    elif isinstance(obj, list):
        for item in obj:
            strings.extend(_extract_all_strings_from_object(item))
    return strings


def check_identity_leakage(
    profile: CandidateProfile,
    identity: Identity,
) -> List[str]:
    """Scans structured candidate profile to detect any leaked identity values.
    
    Returns a list of detected leakage warnings.
    """
    leakage_warnings: List[str] = []
    profile_dict = profile.model_dump()
    all_text = " ".join(_extract_all_strings_from_object(profile_dict)).lower()

    # Check email leakage
    if identity.email and len(identity.email.strip()) > 3:
        if identity.email.strip().lower() in all_text:
            msg = f"LEAKAGE WARNING: Candidate email '{identity.email}' detected inside profile."
            logger.warning(msg)
            leakage_warnings.append(msg)

    # Check phone leakage
    if identity.phone and len(identity.phone.strip()) > 6:
        # Check clean digits
        phone_digits = re.sub(r"\D", "", identity.phone)
        all_digits = re.sub(r"\D", "", all_text)
        if len(phone_digits) >= 7 and phone_digits in all_digits:
            msg = f"LEAKAGE WARNING: Candidate phone '{identity.phone}' detected inside profile."
            logger.warning(msg)
            leakage_warnings.append(msg)

    # Check full name leakage
    if identity.name and len(identity.name.strip()) > 3:
        if identity.name.strip().lower() in all_text:
            msg = f"LEAKAGE WARNING: Candidate name '{identity.name}' detected inside profile."
            logger.warning(msg)
            leakage_warnings.append(msg)

    return leakage_warnings


def sanitize_profile_for_scoring(
    profile: CandidateProfile,
    identity: Identity,
    blind_mode: bool,
) -> Tuple[CandidateProfile, List[str]]:
    """Sanitizes candidate profile for scoring, ensuring zero identity leakage if blind_mode is active."""
    leakages: List[str] = []
    if not blind_mode:
        return profile, leakages

    # Deep copy profile
    clean_profile = copy.deepcopy(profile)

    # Check and report leakage
    leakages = check_identity_leakage(clean_profile, identity)

    # Scrub any leaked strings in text fields
    if identity.name and len(identity.name.strip()) > 2:
        name_sub = identity.name.strip()
        for exp in clean_profile.experience:
            if exp.responsibilities_text:
                exp.responsibilities_text = re.sub(
                    re.escape(name_sub), "[REDACTED_NAME]", exp.responsibilities_text, flags=re.IGNORECASE
                )
        for proj in clean_profile.projects:
            if proj.description:
                proj.description = re.sub(
                    re.escape(name_sub), "[REDACTED_NAME]", proj.description, flags=re.IGNORECASE
                )

    if identity.email:
        email_sub = identity.email.strip()
        for exp in clean_profile.experience:
            if exp.responsibilities_text:
                exp.responsibilities_text = re.sub(
                    re.escape(email_sub), "[REDACTED_EMAIL]", exp.responsibilities_text, flags=re.IGNORECASE
                )

    return clean_profile, leakages
