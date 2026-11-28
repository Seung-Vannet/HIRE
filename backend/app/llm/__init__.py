"""LLM Provider factory and export."""

from backend.app.core.config import settings
from backend.app.llm.base import LLMProvider
from backend.app.llm.mock import MockProvider
from backend.app.llm.api import APIProvider


def get_llm_provider() -> LLMProvider:
    """Returns the configured LLMProvider instance."""
    provider_type = settings.LLM_PROVIDER.lower().strip()
    if provider_type in ["api", "openai", "gemini", "anthropic", "generic_openai"]:
        if settings.LLM_API_KEY:
            return APIProvider()
        # If API requested but no key provided, default to Mock for safety
        return MockProvider()
    return MockProvider()


__all__ = ["LLMProvider", "MockProvider", "APIProvider", "get_llm_provider"]
