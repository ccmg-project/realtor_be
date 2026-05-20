"""Context packing utilities for chat orchestration."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class ContextManagerConfig:
    history_window: int = 10
    token_budget: int = 6000
    max_context_items: int = 5
    summarize_threshold: int = 12


class ContextManager:
    def __init__(self, config: ContextManagerConfig | None = None) -> None:
        self.config = config or ContextManagerConfig()

    def build_context(self, session_context: dict[str, Any], client_context: dict[str, Any], search_context: dict[str, Any], history: list[dict[str, Any]]) -> dict[str, Any]:
        packed_history = self._pack_history(history)
        packed = {
            "session": session_context,
            "client": client_context,
            "search": self._truncate_search_context(search_context),
            "history": packed_history,
        }
        return packed

    def should_summarize(self, history: list[dict[str, Any]]) -> bool:
        return len(history) >= self.config.summarize_threshold

    def _pack_history(self, history: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return history[-self.config.history_window:]

    def _truncate_search_context(self, search_context: dict[str, Any]) -> dict[str, Any]:
        if not search_context:
            return {}
        items = search_context.get("items") or search_context.get("results") or []
        truncated = dict(search_context)
        truncated["items"] = items[: self.config.max_context_items]
        return truncated
