"""Session loading step for chat orchestration."""
from __future__ import annotations

from typing import TYPE_CHECKING

from app.models.chat import ChatSession
from app.orchestrator.state.chat_state import ChatOrchestrationState

if TYPE_CHECKING:
    from app.services.chat import ChatService


def load_session_state(service: ChatService, state: ChatOrchestrationState) -> ChatSession:
    session = service.get_session_by_scope(
        tenant_id=state.tenant_id,
        broker_user_id=state.broker_user_id,
        session_id=state.session_id,
    )
    state.session_context = {
        "id": session.id,
        "tenant_id": session.tenant_id,
        "broker_user_id": session.broker_user_id,
        "client_id": session.client_id,
        "title": session.title,
        "status": session.status,
        "summary_text": session.summary_text,
        "context_json": session.context_json or {},
    }
    
    recent_messages = service.db.get_recent_messages(session.id, limit=11)
    history_list = []
    for msg in recent_messages:
        # Exclude the current active message from history to prevent duplication
        if msg.sender_type == "user" and msg.content == state.message_text:
            continue
        history_list.append({"sender_type": msg.sender_type, "content": msg.content})
    state.history = history_list

    state.append_trace("session_loader", session_id=session.id, client_id=session.client_id)
    return session
