"""Gemini LLM provider."""
from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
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

    def invoke_messages(self, messages: list[tuple[str, str]]) -> str:
        lc_messages = []
        for role, content in messages:
            if role == "system":
                lc_messages.append(SystemMessage(content=content))
            else:
                lc_messages.append(HumanMessage(content=content))
        response = self.model.invoke(lc_messages)
        return getattr(response, "content", None) or str(response)

    def invoke_structured(self, messages: list[tuple[str, str]], schema: dict[str, Any]) -> dict[str, Any]:
        """Use Gemini's native JSON response and parse it."""
        lc_messages = []
        for role, content in messages:
            if role == "system":
                lc_messages.append(SystemMessage(content=content))
            else:
                lc_messages.append(HumanMessage(content=content))

        import json
        schema_hint = f"\n\nRespond ONLY with valid JSON matching this schema:\n{json.dumps(schema, ensure_ascii=False)}"
        if lc_messages:
            last = lc_messages[-1]
            lc_messages[-1] = type(last)(content=last.content + schema_hint)

        response = self.model.invoke(lc_messages)
        raw = getattr(response, "content", None) or str(response)
        return self._parse_json(raw)
