"""Deterministic Mock LLM Provider for offline operation, testing, and CI."""

import re
from typing import Any, Dict, List, Optional
from backend.app.llm.base import (
    LLMProvider,
    PROMPT_VERSION_CV_PARSE,
    PROMPT_VERSION_JOB_PARSE,
    PROMPT_VERSION_JUDGE,
)
from backend.app.core.logging import logger


class MockProvider(LLMProvider):
    """Offline deterministic provider that extracts fields and real evidence snippets from text."""

    def __init__(self, model_name: str = "mock-deterministic-v1"):
        self._model_name = model_name

    @property
    def provider_name(self) -> str:
        return "mock"

    @property
    def model_name(self) -> str:
        return self._model_name

    def parse_cv_text(self, raw_text: str) -> Dict[str, Any]:
        """Extracts structured fields and extracts actual substrings from raw_text as evidence."""
        logger.info(
            f"MockProvider parsing CV text (length {len(raw_text)} chars) with {self.model_name}"
        )

        lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

        # 1. Identity extraction
        # Email
        email_match = re.search(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", raw_text)
        email = email_match.group(0) if email_match else None

        # Phone
        phone_match = re.search(
            r"(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}",
            raw_text,
        )
        phone = phone_match.group(0) if phone_match else None

        # Name: usually the first non-header line or line before email
        name = None
        if lines:
            for candidate_line in lines[:5]:
                # If line is short and doesn't have @ or numbers
                if (
                    len(candidate_line.split()) in [2, 3, 4]
                    and "@" not in candidate_line
                    and not any(char.isdigit() for char in candidate_line)
                    and not any(
                        kw in candidate_line.lower()
                        for kw in ["curriculum", "resume", "cv", "page", "developer", "engineer"]
                    )
                ):
                    name = candidate_line
                    break
        if not name and lines:
            name = lines[0][:40]

        # Location heuristic
        location = None
        loc_patterns = [
            r"(?:Location|Address|Based in)[:\s]+([^\n,]+,\s*[^\n]+)",
            r"([A-Z][a-zA-Z\s]+,\s*(?:USA|UK|Canada|Germany|France|Australia|Vietnam|Singapore|[A-Z]{2}))",
        ]
        for pat in loc_patterns:
            m = re.search(pat, raw_text)
            if m:
                location = m.group(1).strip()
                break

        # 2. Education extraction
        education = []
        edu_keywords = ["bachelor", "master", "phd", "doctorate", "bs", "ms", "bsc", "msc", "degree"]
        for line in lines:
            lower = line.lower()
            if any(k in lower for k in edu_keywords):
                degree = "Bachelor"
                if "master" in lower or "msc" in lower or "ms in" in lower:
                    degree = "Master"
                elif "phd" in lower or "doctor" in lower:
                    degree = "PhD"

                # Find year
                year_match = re.search(r"\b(19\d{2}|20\d{2})\b", line)
                end_year = int(year_match.group(1)) if year_match else None
                start_year = end_year - 4 if end_year else None

                field = "Computer Science"
                if "data" in lower:
                    field = "Data Science"
                elif "business" in lower:
                    field = "Business Administration"
                elif "software" in lower:
                    field = "Software Engineering"

                institution = "University"
                for word in line.split(","):
                    if "university" in word.lower() or "institute" in word.lower() or "college" in word.lower():
                        institution = word.strip()
                        break

                education.append(
                    {
                        "degree": degree,
                        "field": field,
                        "institution": institution,
                        "start_year": start_year,
                        "end_year": end_year,
                        "evidence": line[:200],
                    }
                )

        if not education and "education" in raw_text.lower():
            # Find snippet containing education
            idx = raw_text.lower().find("education")
            snippet = raw_text[idx : idx + 150].strip()
            education.append(
                {
                    "degree": "Bachelor",
                    "field": "Computer Science",
                    "institution": "Technical University",
                    "start_year": 2016,
                    "end_year": 2020,
                    "evidence": snippet,
                }
            )

        # 3. Experience extraction
        experience = []
        exp_patterns = [
            r"(Senior\s+\w+|\w+\s+Engineer|\w+\s+Developer|Data\s+Scientist|Product\s+Manager|Analyst)",
        ]
        date_pattern = r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|[0-9]{2})[a-z]*[\s\.\,\-\/]+(?:19\d{2}|20\d{2}))\s*(?:-|to|–)\s*((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|[0-9]{2})[a-z]*[\s\.\,\-\/]+(?:19\d{2}|20\d{2})|present|current)"

        for i, line in enumerate(lines):
            date_match = re.search(date_pattern, line, re.IGNORECASE)
            if date_match or any(
                title_kw in line.lower()
                for title_kw in [
                    "software engineer",
                    "developer",
                    "data scientist",
                    "architect",
                    "manager",
                    "analyst",
                ]
            ):
                start_str = "2020-01"
                end_str = "present"
                if date_match:
                    # Look for YYYY
                    years = re.findall(r"\b(19\d{2}|20\d{2})\b", line)
                    if len(years) >= 2:
                        start_str = f"{years[0]}-01"
                        end_str = f"{years[1]}-01"
                    elif len(years) == 1:
                        start_str = f"{years[0]}-01"
                        if "present" in line.lower() or "current" in line.lower():
                            end_str = "present"
                        else:
                            end_str = f"{years[0]}-12"

                resp_text = (
                    lines[i + 1] if i + 1 < len(lines) else "Responsible for development."
                )
                experience.append(
                    {
                        "title": line.split("-")[0].split(":")[0].strip()[:50] or "Software Engineer",
                        "employer": "Tech Corp",
                        "start": start_str,
                        "end": end_str,
                        "months": 0,  # Will be calculated by normalization
                        "responsibilities_text": resp_text,
                        "evidence": line[:200],
                    }
                )

        # 4. Skills extraction: search for known common skills in text
        skill_candidates = [
            "Python",
            "JavaScript",
            "TypeScript",
            "FastAPI",
            "Docker",
            "SQL",
            "PostgreSQL",
            "React",
            "Machine Learning",
            "Deep Learning",
            "PyTorch",
            "TensorFlow",
            "Scikit-learn",
            "Pandas",
            "NumPy",
            "Kubernetes",
            "AWS",
            "Git",
            "CI/CD",
            "PowerBI",
            "Tableau",
            "Java",
            "C++",
            "Go",
            "Linux",
        ]
        found_skills = []
        for s in skill_candidates:
            if re.search(rf"\b{re.escape(s)}\b", raw_text, re.IGNORECASE):
                found_skills.append(s)

        # 5. Languages extraction
        languages = []
        lang_candidates = ["English", "French", "German", "Spanish", "Vietnamese", "Chinese", "Japanese"]
        for lang in lang_candidates:
            if re.search(rf"\b{lang}\b", raw_text, re.IGNORECASE):
                # Find matching snippet
                m = re.search(rf"([^.\n]*\b{lang}\b[^.\n]*)", raw_text, re.IGNORECASE)
                evidence = m.group(0).strip() if m else lang
                level = "fluent" if "fluent" in evidence.lower() or "native" in evidence.lower() else "conversational"
                languages.append({"name": lang, "level": level, "evidence": evidence[:150]})

        if not languages:
            languages.append({"name": "English", "level": "fluent", "evidence": None})

        # 6. Certificates & Projects
        certificates = []
        cert_matches = re.findall(
            r"((?:AWS|Google|Microsoft|Certified|Coursera)[^\n.,]{5,50})",
            raw_text,
            re.IGNORECASE,
        )
        for c in cert_matches[:3]:
            certificates.append(c.strip())

        projects = []
        proj_idx = raw_text.lower().find("project")
        if proj_idx != -1:
            snippet = raw_text[proj_idx : proj_idx + 200].strip()
            projects.append(
                {
                    "name": "Featured Project",
                    "description": snippet[:150],
                    "evidence": snippet,
                }
            )

        return {
            "identity": {
                "name": name,
                "email": email,
                "phone": phone,
                "location": location,
                "raw_evidence": f"{name or ''} {email or ''} {phone or ''}".strip(),
            },
            "profile": {
                "education": education,
                "experience": experience,
                "skills": found_skills or ["General Software Engineering"],
                "languages": languages,
                "certificates": certificates,
                "projects": projects,
                "total_relevant_months": 0,
                "evidence": {},
                "verified_by_hr": False,
            },
        }

    def propose_job_requirements(self, description: str) -> Dict[str, Any]:
        """Proposes structured requirements from description."""
        logger.info(
            f"MockProvider proposing job requirements with {self.model_name}"
        )
        desc_lower = description.lower()

        # Years
        years_match = re.search(r"(\d+)\+?\s*years?", desc_lower)
        required_years = float(years_match.group(1)) if years_match else 2.0

        # Education
        education_level = "bachelor"
        if "master" in desc_lower:
            education_level = "master"
        elif "phd" in desc_lower or "doctorate" in desc_lower:
            education_level = "phd"

        # Skills
        must_have = []
        nice_to_have = []

        skill_checks = [
            ("Python", 5),
            ("SQL", 4),
            ("FastAPI", 4),
            ("Docker", 3),
            ("React", 3),
            ("Machine Learning", 5),
            ("AWS", 3),
            ("Git", 3),
        ]
        for skill, imp in skill_checks:
            if re.search(rf"\b{re.escape(skill.lower())}\b", desc_lower):
                if imp >= 4:
                    must_have.append({"name": skill, "importance": imp})
                else:
                    nice_to_have.append({"name": skill, "importance": imp})

        if not must_have:
            must_have.append({"name": "Python", "importance": 5})
        if not nice_to_have:
            nice_to_have.append({"name": "Docker", "importance": 3})

        # Languages
        languages = [{"name": "English", "min_level": "fluent"}]

        return {
            "title": "Proposed Role",
            "must_have_skills": must_have,
            "nice_to_have_skills": nice_to_have,
            "required_years": required_years,
            "education_level": education_level,
            "required_languages": languages,
        }

    def judge_candidate(
        self,
        anonymized_profile: Dict[str, Any],
        job_requirements: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Method D mock judge."""
        return {
            "subscores": {
                "skills": 0.85,
                "experience": 0.80,
                "education": 0.90,
                "language": 1.0,
            },
            "reasons": "Candidate satisfies primary programming and framework prerequisites with strong background.",
            "evidence": "Matches profile skills and experience duration.",
        }
