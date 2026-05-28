"""Helpers for rolling chat summary updates."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from app.models.chat import ChatMessage, ChatSession
from app.core.logger import logger


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SUMMARY_TURN_LIMIT = 5
SUMMARY_WINDOW_MESSAGE_LIMIT = SUMMARY_TURN_LIMIT * 2  # 5 user + 5 assistant turns
SUMMARY_MAX_TEXT_LENGTH = 1000

MEMORY_KEY_SUMMARY_CURSOR = "summary_cursor_id"
MEMORY_KEY_CLIENT_ID = "memory_client_id"
MEMORY_KEY_SCOPE = "memory_scope_key"
MEMORY_KEY_MEMORY_VERSION = "memory_version"
MEMORY_VERSION = 1


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class SummaryChunk:
    """A complete, ordered batch of messages ready for summarisation."""
    messages: list[ChatMessage]
    last_message_id: int


# ---------------------------------------------------------------------------
# Text cleaning
# ---------------------------------------------------------------------------

def clean_assistant_message(text: str) -> str:
    """Strip detailed property descriptions and comparison tables from AI messages.

    Keeps the high-level structure (BĐS headings) while removing verbose specs
    so that downstream LLM calls consume fewer tokens.
    """
    if not text:
        return text

    lines = text.split("\n")
    cleaned: list[str] = []
    in_listing_details = False
    in_comparison_table = False

    for line in lines:
        stripped = line.strip()

        # Collapse markdown comparison tables to a single placeholder line
        if "|" in stripped and any(x in stripped for x in ("Tiêu chí", "Giá", "Diện tích", "---")):
            if not in_comparison_table:
                in_comparison_table = True
                cleaned.append("[Bảng so sánh BĐS đã được rút gọn]")
            continue
        elif in_comparison_table and "|" in stripped:
            continue
        else:
            in_comparison_table = False

        # Keep the BĐS heading line but flag that detail lines follow
        if re.match(r"^(\*?\s*BĐS\s*\d+:|Mã số\s*\d+:)", stripped, re.IGNORECASE):
            in_listing_details = True
            cleaned.append(f"- {stripped}")
            continue

        # Skip property detail lines that follow a BĐS heading
        if in_listing_details:
            detail_prefixes = (
                "Giá:", "Diện tích:", "Đặc điểm:", "Địa chỉ:", "Mô tả:",
                "Lý do:", "Tiêu chí:", "Số tầng:", "Vị trí:", "Ưu điểm:", "Hạn chế:",
            )
            if stripped.startswith(detail_prefixes) or not stripped:
                continue
            in_listing_details = False

        cleaned.append(line)

    return "\n".join(cleaned)


# ---------------------------------------------------------------------------
# Private extraction helpers
# ---------------------------------------------------------------------------

def _extract_street_name(title: str) -> str:
    """Extract the street name from a DB listing title.

    Examples::
        'Đặng Văn Ngữ 48/41 2 3.2...'           → 'Đặng Văn Ngữ'
        'Tô Ngọc Vân ( Thửa 25 Tờ 10) 40/30'    → 'Tô Ngọc Vân'
    """
    if not title:
        return ""
    match = re.match(r"^((?:[^\d(]+?)(?=[\d(]|$))", title.strip())
    if not match:
        return ""
    street = re.sub(r"[\s()\[\]/,]+$", "", match.group(1).strip())
    return street


def _extract_address_street(address_text: str) -> str:
    """Extract the street name from an address string.

    Examples::
        'Mặt phố Văn Ngữ, Ward 27085...'    → 'Văn Ngữ'
        '138, Võ Văn Hát, Ward 26888...'     → 'Võ Văn Hát'
    """
    if not address_text:
        return ""
    for raw_part in address_text.split(","):
        part = re.sub(r"^(Mặt\s+phố|Mặt\s+tiền)\s*", "", raw_part.strip(), flags=re.IGNORECASE).strip()
        if re.fullmatch(r"[\d\s]+", part):
            continue
        if re.match(r"^(Ward|District|Province)\b", part, re.IGNORECASE):
            continue
        if part and len(part) >= 3:
            return part
    return ""


# ---------------------------------------------------------------------------
# Public: listing extraction
# ---------------------------------------------------------------------------

def extract_recommended_listings(response_text: str, search_context: dict[str, Any]) -> list[int]:
    """Return IDs of listings that the AI actually recommended in *response_text*.

    Uses three matching strategies in order:
    1. Numbered label — "BĐS 1", "BĐS 2", …
    2. Street name from DB title (before the first digit / parenthesis)
    3. Street name parsed from address_text field
    """
    if not response_text or not search_context or "items" not in search_context:
        return []

    recommended_ids: list[int] = []
    response_lower = response_text.lower()

    for i, item in enumerate(search_context["items"], 1):
        listing_id = item.get("id")
        if not listing_id:
            continue

        title = item.get("title", "")
        address_text = item.get("address_text", "")
        matched = False

        # Strategy 1: numbered label
        if re.search(rf"(BĐS\s*{i}|Bất\s*động\s*sản\s*{i}|Mã\s*số\s*{i})", response_text, re.IGNORECASE):
            matched = True

        # Strategy 2: street name from title
        if not matched:
            street = _extract_street_name(title)
            if len(street) >= 8 and street.lower() in response_lower:
                matched = True
                logger.debug("[extract_listings] Matched %s via title street '%s'", listing_id, street)

        # Strategy 3: street name from address
        if not matched:
            addr_street = _extract_address_street(address_text)
            if len(addr_street) >= 5 and addr_street.lower() in response_lower:
                matched = True
                logger.debug("[extract_listings] Matched %s via address street '%s'", listing_id, addr_street)

        if matched:
            recommended_ids.append(listing_id)

    return list(dict.fromkeys(recommended_ids))  # deduplicate, preserve order


# ---------------------------------------------------------------------------
# Public: text utilities
# ---------------------------------------------------------------------------

def truncate_text(text: str, limit: int = SUMMARY_MAX_TEXT_LENGTH) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + "\n... [Nội dung dài đã được rút gọn để tiết kiệm token] ..."


def build_summary_messages(messages: list[ChatMessage]) -> list[dict[str, str]]:
    """Convert chat messages into a compact summary input format."""
    result: list[dict[str, str]] = []
    for msg in messages:
        if msg.sender_type == "user":
            role, content = "Broker", msg.content
        elif msg.sender_type == "assistant":
            role, content = "AI", truncate_text(clean_assistant_message(msg.content))
        else:
            role, content = msg.sender_type.title(), truncate_text(clean_assistant_message(msg.content))
        result.append({"role": role, "content": content})
    return result


def get_summary_conversation_text(messages: list[ChatMessage]) -> str:
    """Format recent messages for the summary prompt."""
    return "\n".join(
        f"{item['role']}: {item['content']}"
        for item in build_summary_messages(messages)
    )


def select_summary_chunk(messages: list[ChatMessage], summary_cursor_id: int) -> SummaryChunk | None:
    """Return the next complete summary chunk (up to 5 turns) after the cursor.

    Returns None if there are not enough pending messages to form a full chunk.
    """
    pending = [msg for msg in messages if msg.id > summary_cursor_id]
    if len(pending) < SUMMARY_WINDOW_MESSAGE_LIMIT:
        return None
    chunk = pending[:SUMMARY_WINDOW_MESSAGE_LIMIT]
    return SummaryChunk(messages=chunk, last_message_id=chunk[-1].id)


def select_summary_turn_count(messages: list[ChatMessage], summary_cursor_id: int) -> int:
    pending = [msg for msg in messages if msg.id > summary_cursor_id]
    return sum(1 for msg in pending if msg.sender_type == "user")


# ---------------------------------------------------------------------------
# Public: session memory helpers
# ---------------------------------------------------------------------------

def get_memory_context(session: ChatSession) -> dict[str, Any]:
    """Return the lightweight memory metadata stored on the session."""
    return session.context_json or {}


def is_large_context_shift(session: ChatSession) -> bool:
    """Return True when the session context changed enough to warrant a memory refresh."""
    ctx = get_memory_context(session)
    return (
        ctx.get(MEMORY_KEY_MEMORY_VERSION) != MEMORY_VERSION
        or ctx.get(MEMORY_KEY_SCOPE) != build_memory_scope_key(session)
    )


def build_memory_scope_key(session: ChatSession) -> str:
    """Build the stable Mem0 scope key for a session/client pair."""
    client_part = str(session.client_id) if session.client_id is not None else "none"
    return f"session:{session.id}:client:{client_part}"


def update_session_checkpoint(session: ChatSession, last_message_id: int) -> None:
    ctx = dict(session.context_json or {})
    ctx[MEMORY_KEY_SUMMARY_CURSOR] = last_message_id
    ctx[MEMORY_KEY_CLIENT_ID] = session.client_id
    ctx[MEMORY_KEY_SCOPE] = build_memory_scope_key(session)
    ctx[MEMORY_KEY_MEMORY_VERSION] = MEMORY_VERSION
    session.context_json = ctx
