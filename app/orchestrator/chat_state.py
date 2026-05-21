"""Typed state objects for chat orchestration."""
from __future__ import annotations

from dataclasses import dataclass, field
import time
from datetime import datetime
from typing import Any


@dataclass(slots=True)
class ChatOrchestrationState:
    session_id: int
    tenant_id: int
    broker_user_id: int
    client_id: int | None
    message_text: str
    user_message_id: int | None = None
    intent: str = ""
    intent_confidence: float = 0.0
    extracted_filters: dict[str, Any] = field(default_factory=dict)
    history: list[dict[str, Any]] = field(default_factory=list)
    memories: list[str] = field(default_factory=list)
    response_text: str = ""
    trace_meta: dict[str, Any] = field(default_factory=dict)
    session_context: dict[str, Any] = field(default_factory=dict)
    client_context: dict[str, Any] = field(default_factory=dict)
    search_context: dict[str, Any] = field(default_factory=dict)
    start_time: float = field(default_factory=time.perf_counter)
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def append_trace(self, step: str, **meta: Any) -> None:
        steps = self.trace_meta.setdefault("steps", [])
        steps.append({"step": step, **meta})
