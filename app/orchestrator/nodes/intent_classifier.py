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


def _has_real_estate_indicators(text: str) -> bool:
    """Check if the text contains any real estate or search-specific keywords."""
    import re
    text_lower = text.lower()
    
    # Standard accented patterns
    pattern = re.compile(
        r"\b(nhà|căn|chung\s+cư|đất|tỷ|tỉ|triệu|tr|m2|phòng|pn|wc|thuê|bán|mua|tìm|kiếm|giá|diện\s+tích|biệt\s+thự|phòng\s+trọ|kho|xưởng|quận|hướng|ban\s+công|phân\s+khúc|dự\s+án)\b",
        re.IGNORECASE
    )
    # Non-accented variations
    pattern_no_accent = re.compile(
        r"\b(nha|can|chung\s+cu|dat|ty|ti|trieu|phong|thue|ban|mua|tim|kiem|gia|dien\s+tich|biet\s+thu|phong\s+tro|quan|huong|ban\s+cong|phan\s+khuc|du\s+an)\b",
        re.IGNORECASE
    )
    return bool(pattern.search(text_lower) or pattern_no_accent.search(text_lower))


def classify_intent(
    llm: BaseLLMProvider,
    prompt_manager: PromptManager,
    state: ChatOrchestrationState,
) -> ChatOrchestrationState:
    """Classify the broker's message intent using LLM structured output."""
    import re
    query_stripped = state.message_text.strip()
    
    # ── Regex Greeting Check ──
    # Expand patterns to support common accented and unaccented greetings, thank yous, and okays.
    greeting_patterns = re.compile(
        r"^(xin\s+chào|chào|hello|hi|hey|alo|chào\s+bạn|chào\s+ai|tên\s+là|tôi\s+tên\s+là"
        r"|chao|xin\s+chao|chao\s+ban|chao\s+ai|ten\s+la|toi\s+ten\s+la"
        r"|cảm\s+ơn|cám\s+ơn|cam\s+on|thanks|thank\s+you"
        r"|ok|oke|okay|bắt\s+đầu|bat\s+dau)\b",
        re.IGNORECASE
    )
    
    # Only perform regex greeting classification if the query doesn't suggest real estate intent.
    if (
        len(query_stripped) < 60 
        and not _has_real_estate_indicators(query_stripped) 
        and greeting_patterns.search(query_stripped)
    ):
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
            logger.warning("LLM returned invalid intent '%s', falling back", intent)
            # Use smart fallback intent based on query content
            intent = DEFAULT_INTENT if _has_real_estate_indicators(query_stripped) else "greeting"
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
        fallback_intent = DEFAULT_INTENT if _has_real_estate_indicators(query_stripped) else "greeting"
        logger.exception("Intent classification failed, defaulting to '%s'", fallback_intent)
        state.intent = fallback_intent
        state.intent_confidence = 0.0
        state.extracted_filters = {}
        state.append_trace("intent_classifier.fallback", intent=fallback_intent)

    return state
