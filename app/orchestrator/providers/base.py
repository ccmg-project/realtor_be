"""Base LLM provider abstractions."""
from __future__ import annotations

from abc import ABC, abstractmethod

from langchain_core.messages import BaseMessage


class BaseLLMProvider(ABC):
    """Common interface for LLM providers."""

    @abstractmethod
    def invoke(self, prompt: str) -> str:
        raise NotImplementedError

    def invoke_messages(self, messages: list[BaseMessage]) -> str:
        prompt = "\n".join(getattr(message, "content", str(message)) for message in messages)
        return self.invoke(prompt)
