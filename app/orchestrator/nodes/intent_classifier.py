"""Intent classification node for chat orchestration."""
from __future__ import annotations

import logging
from typing import Any

from app.orchestrator.chat_state import ChatOrchestrationState
from app.orchestrator.prompt_manager import PromptManager
from app.orchestrator.providers.base import BaseLLMProvider

logger = logging.getLogger(__name__)

VALID_INTENTS = {"greeting", "search", "consult", "client_info", "price_check"}
DEFAULT_INTENT = "consult"

INTENT_SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {"type": "string", "enum": list(VALID_INTENTS)},
        "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
        "reasoning": {"type": "string"},
        "filters": {
            "type": "object",
            "properties": {
                "min_price": {"type": "number", "description": "Minimum price in VND"},
                "max_price": {"type": "number", "description": "Maximum price in VND"},
                "min_area": {"type": "number", "description": "Minimum area in m2"},
                "max_area": {"type": "number", "description": "Maximum area in m2"},
                "min_room": {"type": "integer"},
                "property_type": {"type": "string", "description": "e.g., apartment, house, land, office"},
                "listing_type": {"type": "string", "description": "sale or rent"}
            },
            "description": "Extracted search filters. Null if no filters found or not a search intent."
        }
    },
    "required": ["intent", "confidence", "reasoning"],
}


def _format_recent_history(history: list[dict[str, Any]], limit: int = 4) -> str:
    """Format the last N messages for intent classification context."""
    if not history:
        return "Không có lịch sử."
    recent = history[-limit:]
    lines = []
    for item in recent:
        role = 'Broker' if item['sender_type'] == 'user' else 'AI'
        content = item['content']
        if len(content) > 400:
            content = content[:400] + "... [rút gọn]"
        lines.append(f"{role}: {content}")
    return "\n".join(lines)


def classify_intent(
    llm: BaseLLMProvider,
    prompt_manager: PromptManager,
    state: ChatOrchestrationState,
) -> ChatOrchestrationState:
    """Classify the broker's message intent using LLM structured output."""
    import re
    query_stripped = state.message_text.strip()
    
    # ── Regex Greeting Check ──
    greeting_patterns = re.compile(
        r"^(xin\s+chào|chào|hello|hi|hey|alo|chào\s+bạn|chào\s+ai|tên\s+là|tôi\s+tên\s+là)\b",
        re.IGNORECASE
    )
    if len(query_stripped) < 60 and greeting_patterns.search(query_stripped):
        state.intent = "greeting"
        state.intent_confidence = 1.0
        state.extracted_filters = {}
        state.append_trace("intent_classifier.regex_greeting", intent="greeting")
        return state

    messages = prompt_manager.render_messages(
        "intent_classifier",
        {
            "history": _format_recent_history(state.history),
            "message": state.message_text,
        },
    )

    try:
        result = llm.invoke_structured(messages, INTENT_SCHEMA)
        intent = result.get("intent", DEFAULT_INTENT)
        confidence = float(result.get("confidence", 0.0))

        if intent not in VALID_INTENTS:
            logger.warning("LLM returned invalid intent '%s', falling back to '%s'", intent, DEFAULT_INTENT)
            intent = DEFAULT_INTENT
            confidence = 0.0

        filters = result.get("filters") or {}

        state.intent = intent
        state.intent_confidence = confidence
        state.extracted_filters = filters
        state.append_trace(
            "intent_classifier",
            intent=intent,
            confidence=confidence,
            filters=filters,
            reasoning=result.get("reasoning", ""),
        )

    except Exception:
        logger.exception("Intent classification failed, defaulting to '%s'", DEFAULT_INTENT)
        state.intent = DEFAULT_INTENT
        state.intent_confidence = 0.0
        state.extracted_filters = {}
        state.append_trace("intent_classifier.fallback", intent=DEFAULT_INTENT)

    return state
