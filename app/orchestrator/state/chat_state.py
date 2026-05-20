"""Typed state objects for chat orchestration."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(slots=True)
class ChatOrchestrationState:
    session_id: int
    tenant_id: int
    broker_user_id: int
    client_id: int | None
    message_text: str
    history: list[dict[str, Any]] = field(default_factory=list)
    retrieved_context: dict[str, Any] = field(default_factory=dict)
    response_text: str = ""
    trace_meta: dict[str, Any] = field(default_factory=dict)
    session_context: dict[str, Any] = field(default_factory=dict)
    client_context: dict[str, Any] = field(default_factory=dict)
    search_context: dict[str, Any] = field(default_factory=dict)
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def append_trace(self, step: str, **meta: Any) -> None:
        steps = self.trace_meta.setdefault("steps", [])
        steps.append({"step": step, **meta})

    def set_context(self, source: str, value: dict[str, Any]) -> None:
        if source == "session":
            self.session_context = value
        elif source == "client":
            self.client_context = value
        elif source == "search":
            self.search_context = value
        self.retrieved_context[source] = value
