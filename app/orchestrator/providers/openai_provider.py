"""OpenAI LLM provider."""
from __future__ import annotations

from langchain_openai import ChatOpenAI

from app.core.config import get_settings
from app.orchestrator.providers.base import BaseLLMProvider


class OpenAIProvider(BaseLLMProvider):
    def __init__(self) -> None:
        settings = get_settings()
        self.model = ChatOpenAI(
            model=settings.llm_model,
            api_key=settings.openai_api_key,
            temperature=settings.llm_temperature,
        )

    def invoke(self, prompt: str) -> str:
        response = self.model.invoke(prompt)
        return getattr(response, "content", None) or str(response)
