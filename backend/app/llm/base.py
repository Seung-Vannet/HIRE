"""LLM Provider abstraction and shared validation utilities."""

from abc import ABC, abstractmethod
import json
import re
from typing import Any, Dict, Optional, Type
from pydantic import BaseModel, ValidationError
from backend.app.core.logging import logger

PROMPT_VERSION_CV_PARSE = "v1.0.0"
PROMPT_VERSION_JOB_PARSE = "v1.0.0"
PROMPT_VERSION_JUDGE = "v1.0.0"


class LLMProvider(ABC):
    """Abstract interface for LLM providers."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Name of the provider implementation."""
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Active model identifier."""
        pass

    @abstractmethod
    def parse_cv_text(self, raw_text: str) -> Dict[str, Any]:
        """Extracts structured identity and profile data from raw CV text.
        
        Must return a dict adhering to CandidateExtractionResult schema.
        """
        pass

    @abstractmethod
    def propose_job_requirements(self, description: str) -> Dict[str, Any]:
        """Suggests structured requirements from raw job description text."""
        pass

    @abstractmethod
    def judge_candidate(
        self,
        anonymized_profile: Dict[str, Any],
        job_requirements: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Method D: Evaluates candidate against job requirements using fixed rubric."""
        pass


def extract_and_validate_json(
    raw_response: str,
    schema: Type[BaseModel],
    retry_fn=None,
    model_name: str = "unknown",
    prompt_version: str = "v1.0.0",
) -> BaseModel:
    """Parses JSON from LLM output, validates against Pydantic schema, and retries once if invalid."""
    logger.info(
        f"Validating LLM response with model={model_name}, prompt_version={prompt_version}"
    )

    def _clean_and_parse(text: str) -> Dict[str, Any]:
        cleaned = text.strip()
        # Strip markdown fences if present
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
            cleaned = re.sub(r"\s*```$", "", cleaned)
        return json.loads(cleaned)

    try:
        data = _clean_and_parse(raw_response)
        return schema.model_validate(data)
    except (json.JSONDecodeError, ValidationError) as first_err:
        logger.warning(
            f"First JSON parse/validation attempt failed ({first_err}). Retrying once..."
        )
        if retry_fn:
            retry_raw = retry_fn(error_hint=str(first_err))
            data = _clean_and_parse(retry_raw)
            return schema.model_validate(data)
        raise first_err
