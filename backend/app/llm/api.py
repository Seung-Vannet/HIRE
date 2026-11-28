"""API-based LLM Provider supporting OpenAI, Gemini, and OpenAI-compatible endpoints."""

import json
from typing import Any, Dict, Optional
import httpx
from pydantic import BaseModel
from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.llm.base import (
    LLMProvider,
    extract_and_validate_json,
    PROMPT_VERSION_CV_PARSE,
    PROMPT_VERSION_JOB_PARSE,
    PROMPT_VERSION_JUDGE,
)


class APIProvider(LLMProvider):
    """External LLM provider calling standard HTTP endpoints (OpenAI-compatible)."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
    ):
        self.api_key = api_key or settings.LLM_API_KEY
        self._model = model or settings.LLM_MODEL or "gpt-4o-mini"
        self.base_url = (base_url or settings.LLM_BASE_URL or "https://api.openai.com/v1").rstrip("/")
        self.temperature = settings.LLM_TEMPERATURE

    @property
    def provider_name(self) -> str:
        return "api"

    @property
    def model_name(self) -> str:
        return self._model

    def _call_completion(self, system_prompt: str, user_prompt: str) -> str:
        """Executes an HTTP POST to the OpenAI-compatible chat completions endpoint."""
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model_name,
            "temperature": self.temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

        with httpx.Client(timeout=60.0) as client:
            response = client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

    def parse_cv_text(self, raw_text: str) -> Dict[str, Any]:
        """Parses CV text into structured identity and profile data using external LLM."""
        system_prompt = (
            "You are an expert HR data extraction assistant. "
            "Extract structured information from the provided CV text into strict JSON. "
            "RULES:\n"
            "1. ONLY extract information explicitly present in the text. Do NOT invent facts. If unknown or not found, use null or [].\n"
            "2. For every field (education, experience, skills, languages, certificates, projects), include 'evidence', which MUST be an exact verbatim substring from the CV text.\n"
            "3. Separate personal identity into 'identity' (name, email, phone, location).\n"
            "4. Return strict JSON with keys: 'identity' and 'profile'.\n"
            "'profile' contains: education [{degree, field, institution, start_year, end_year, evidence}], "
            "experience [{title, employer, start (YYYY-MM), end (YYYY-MM or present), responsibilities_text, evidence}], "
            "skills [string], languages [{name, level, evidence}], certificates [string], projects [{name, description, evidence}]."
        )
        user_prompt = f"CV Text:\n{raw_text}"

        def _run_call(error_hint: Optional[str] = None) -> str:
            prompt = user_prompt
            if error_hint:
                prompt += f"\n\nPREVIOUS ATTEMPT RETURNED INVALID JSON: {error_hint}. Please return strictly valid JSON."
            return self._call_completion(system_prompt, prompt)

        raw_output = _run_call()

        class GenericExtractSchema(BaseModel):
            identity: Dict[str, Any]
            profile: Dict[str, Any]

        validated = extract_and_validate_json(
            raw_response=raw_output,
            schema=GenericExtractSchema,
            retry_fn=_run_call,
            model_name=self.model_name,
            prompt_version=PROMPT_VERSION_CV_PARSE,
        )
        return validated.model_dump()

    def propose_job_requirements(self, description: str) -> Dict[str, Any]:
        """Proposes structured job requirements from job description."""
        system_prompt = (
            "You are an HR job analysis assistant. Extract structured candidate requirements from the job description. "
            "Return JSON with keys:\n"
            "- 'title': job title\n"
            "- 'must_have_skills': list of objects {name: str, importance: int from 1 to 5}\n"
            "- 'nice_to_have_skills': list of objects {name: str, importance: int from 1 to 5}\n"
            "- 'required_years': float representing minimum years of experience\n"
            "- 'education_level': 'any', 'bachelor', 'master', or 'phd'\n"
            "- 'required_languages': list of objects {name: str, min_level: str}"
        )

        def _run_call(error_hint: Optional[str] = None) -> str:
            prompt = description
            if error_hint:
                prompt += f"\n\nPREVIOUS ERROR: {error_hint}. Return strictly valid JSON."
            return self._call_completion(system_prompt, prompt)

        raw_output = _run_call()

        class JobReqSchema(BaseModel):
            title: Optional[str] = None
            must_have_skills: list
            nice_to_have_skills: list
            required_years: float = 0.0
            education_level: str = "any"
            required_languages: list

        validated = extract_and_validate_json(
            raw_response=raw_output,
            schema=JobReqSchema,
            retry_fn=_run_call,
            model_name=self.model_name,
            prompt_version=PROMPT_VERSION_JOB_PARSE,
        )
        return validated.model_dump()

    def judge_candidate(
        self,
        anonymized_profile: Dict[str, Any],
        job_requirements: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Method D: Evaluates candidate against job requirements with fixed rubric."""
        system_prompt = (
            "You are a strict, objective HR evaluation judge. You are given an ANONYMIZED candidate profile "
            "and job requirements. Evaluate fit according to a 0.0 to 1.0 scale for skills, experience, education, language. "
            "Return JSON with keys:\n"
            "- 'subscores': {'skills': float, 'experience': float, 'education': float, 'language': float}\n"
            "- 'reasons': detailed rationale\n"
            "- 'evidence': exact snippets from the profile"
        )
        user_prompt = json.dumps(
            {"profile": anonymized_profile, "requirements": job_requirements},
            indent=2,
        )

        def _run_call(error_hint: Optional[str] = None) -> str:
            prompt = user_prompt
            if error_hint:
                prompt += f"\n\nERROR: {error_hint}. Return strictly valid JSON."
            return self._call_completion(system_prompt, prompt)

        raw_output = _run_call()

        class JudgeSchema(BaseModel):
            subscores: Dict[str, float]
            reasons: str
            evidence: str

        validated = extract_and_validate_json(
            raw_response=raw_output,
            schema=JudgeSchema,
            retry_fn=_run_call,
            model_name=self.model_name,
            prompt_version=PROMPT_VERSION_JUDGE,
        )
        return validated.model_dump()
