"""Gemini LLM provider."""
from __future__ import annotations

from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import get_settings
from app.orchestrator.providers.base import BaseLLMProvider


class GeminiProvider(BaseLLMProvider):
    def __init__(self) -> None:
        settings = get_settings()
        self.model = ChatGoogleGenerativeAI(
            model=settings.llm_model,
            google_api_key=settings.gemini_api_key,
            temperature=settings.llm_temperature,
        )

    def invoke(self, prompt: str) -> str:
        response = self.model.invoke(prompt)
        return getattr(response, "content", None) or str(response)
