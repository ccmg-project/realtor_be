"""Helpers for rolling chat summary updates."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.models.chat import ChatMessage, ChatSession


SUMMARY_TURN_LIMIT = 5
SUMMARY_WINDOW_MESSAGE_LIMIT = SUMMARY_TURN_LIMIT * 2  # 5 user queries + 5 assistant replies
SUMMARY_MAX_TEXT_LENGTH = 1000
MEMORY_KEY_SUMMARY_CURSOR = "summary_cursor_id"
MEMORY_KEY_CLIENT_ID = "memory_client_id"
MEMORY_KEY_SCOPE = "memory_scope_key"
MEMORY_KEY_MEMORY_VERSION = "memory_version"
MEMORY_VERSION = 1


@dataclass(slots=True)
class SummaryChunk:
    """A complete, ordered batch of messages to summarize."""

    messages: list[ChatMessage]
    last_message_id: int


def truncate_text(text: str, limit: int = SUMMARY_MAX_TEXT_LENGTH) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + "\n... [Nội dung dài đã được rút gọn để tiết kiệm token] ..."


def build_summary_messages(messages: list[ChatMessage]) -> list[dict[str, str]]:
    """Convert chat messages into a compact summary input format."""
    summary_messages: list[dict[str, str]] = []
    for msg in messages:
        if msg.sender_type == "user":
            role = "Broker"
            content = msg.content
        elif msg.sender_type == "assistant":
            role = "AI"
            content = truncate_text(msg.content)
        else:
            role = msg.sender_type.title()
            content = truncate_text(msg.content)
        summary_messages.append({"role": role, "content": content})
    return summary_messages


def build_summary_text(session: ChatSession, messages: list[ChatMessage]) -> str:
    """Build the prompt text used to refresh rolling summary state."""
    summary_lines = build_summary_messages(messages)
    conversation_text = "\n".join([f"{item['role']}: {item['content']}" for item in summary_lines])
    old_summary = session.summary_text or ""
    return (
        "Hãy tạo tóm tắt mới từ tóm tắt cũ và đoạn hội thoại mới. "
        "Giữ ngắn gọn, rõ ràng, chỉ giữ thông tin quan trọng: tên, sở thích, mục tiêu, ràng buộc của người dùng.\n"
        f"Tóm tắt cũ: {old_summary or 'trống'}\n"
        f"Đoạn hội thoại mới (chưa tóm tắt):\n{conversation_text}"
    )


def select_summary_chunk(messages: list[ChatMessage], summary_cursor_id: int) -> SummaryChunk | None:
    """Return the next complete summary chunk after the cursor.

    The workflow summarizes at most 5 turns (10 messages) per cycle.
    Only a full chunk is returned, so the summary never consumes a partial pair.
    """
    pending = [msg for msg in messages if msg.id > summary_cursor_id]
    if len(pending) < SUMMARY_WINDOW_MESSAGE_LIMIT:
        return None

    chunk = pending[:SUMMARY_WINDOW_MESSAGE_LIMIT]
    last_message_id = chunk[-1].id
    return SummaryChunk(messages=chunk, last_message_id=last_message_id)


def select_summary_turn_count(messages: list[ChatMessage], summary_cursor_id: int) -> int:
    pending = [msg for msg in messages if msg.id > summary_cursor_id]
    return len([msg for msg in pending if msg.sender_type == "user"])


def get_memory_context(session: ChatSession) -> dict[str, Any]:
    """Read the lightweight memory metadata stored on the session."""
    return session.context_json or {}


def is_large_context_shift(session: ChatSession) -> bool:
    """Detect whether the session context changed enough to refresh memory scope."""
    context_json = get_memory_context(session)
    current_version = context_json.get(MEMORY_KEY_MEMORY_VERSION)
    current_scope = context_json.get(MEMORY_KEY_SCOPE)
    if current_version != MEMORY_VERSION:
        return True
    if current_scope != build_memory_scope_key(session):
        return True
    return False


def build_memory_scope_key(session: ChatSession) -> str:
    """Build a stable Mem0 scope key for the current session/client pair."""
    client_part = str(session.client_id) if session.client_id is not None else "none"
    return f"session:{session.id}:client:{client_part}"


def update_session_checkpoint(session: ChatSession, last_message_id: int) -> None:
    context_json = dict(session.context_json or {})
    context_json[MEMORY_KEY_SUMMARY_CURSOR] = last_message_id
    context_json[MEMORY_KEY_CLIENT_ID] = session.client_id
    context_json[MEMORY_KEY_SCOPE] = build_memory_scope_key(session)
    context_json[MEMORY_KEY_MEMORY_VERSION] = MEMORY_VERSION
    session.context_json = context_json
