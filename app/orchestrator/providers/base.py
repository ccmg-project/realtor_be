"""Base LLM provider abstractions."""
from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Any


class BaseLLMProvider(ABC):
    """Common interface for LLM providers."""

    @abstractmethod
    def invoke(self, prompt: str) -> str:
        """Invoke LLM with a single prompt string."""
        raise NotImplementedError

    def invoke_messages(self, messages: list[tuple[str, str]]) -> str:
        """Invoke LLM with (role, content) message pairs.

        Default implementation flattens to a single prompt.
        Providers should override for native message support.
        """
        prompt = "\n".join(f"[{role}]: {content}" for role, content in messages)
        return self.invoke(prompt)

    def invoke_structured(self, messages: list[tuple[str, str]], schema: dict[str, Any]) -> dict[str, Any]:
        """Invoke LLM expecting a JSON response matching the given schema.

        Default implementation parses JSON from the text response.
        Providers should override to use native structured output when available.
        """
        schema_hint = f"\n\nRespond ONLY with valid JSON matching this schema:\n{json.dumps(schema, ensure_ascii=False)}"
        augmented = list(messages)
        if augmented:
            role, content = augmented[-1]
            augmented[-1] = (role, content + schema_hint)
        else:
            augmented.append(("user", schema_hint))

        raw = self.invoke_messages(augmented)
        return self._parse_json(raw)

    def _parse_json(self, text: str) -> dict[str, Any]:
        """Extract JSON from LLM response text, handling markdown code fences and surrounding text."""
        cleaned = text.strip()
        
        # Try to find the outermost JSON object braces
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            json_str = cleaned[start:end+1]
            try:
                return json.loads(json_str)
            except json.JSONDecodeError:
                # If substring parsing fails, fall through to default logic
                pass

        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            lines = lines[1:]  # Remove opening fence
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]  # Remove closing fence
            cleaned = "\n".join(lines).strip()
        return json.loads(cleaned)
