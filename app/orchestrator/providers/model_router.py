"""Model routing for chat LLMs."""
from __future__ import annotations

from app.core.config import get_settings
from app.orchestrator.providers.base import BaseLLMProvider
from app.orchestrator.providers.gemini_provider import GeminiProvider
from app.orchestrator.providers.openai_provider import OpenAIProvider


class ModelRouter:
    def __init__(self) -> None:
        self.settings = get_settings()

    def get_provider(self) -> BaseLLMProvider:
        provider = self.settings.llm_provider.lower().strip()
        if provider == "openai":
            return OpenAIProvider()
        if provider == "gemini":
            return GeminiProvider()
        raise ValueError(f"Invalid LLM provider: {provider}")
