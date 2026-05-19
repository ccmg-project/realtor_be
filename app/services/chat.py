"""Chat business logic service."""
from __future__ import annotations

from typing import Any

from fastapi import Depends

from app.models.chat import ChatMessage, ChatSession
from app.models.user import User
from app.repositories.chat_repository import ChatDatabaseService, build_chat_db
from app.schemas.chat import ChatMessageCreate, ChatMessageResponse, ChatSessionCreate
from app.security.exceptions import ChatForbiddenError, ChatNotFoundError, ChatValidationError


class ChatService:
    """Service layer for chat session lifecycle and message persistence."""

    def __init__(self, db: ChatDatabaseService):
        self.db = db

    def create_session(self, current_user: User, payload: ChatSessionCreate) -> ChatSession:
        self._ensure_tenant_scope(current_user)
        if payload.client_id is not None and payload.client_id < 1:
            raise ChatValidationError("Invalid client_id")

        session = self.db.create(
            {
                "tenant_id": current_user.tenant_id,
                "broker_user_id": current_user.id,
                "client_id": payload.client_id,
                "title": payload.title,
                "status": "active",
                "summary_text": None,
                "context_json": payload.context_json or {},
            }
        )
        self.db.commit()
        self.db.refresh(session)
        return session

    def list_sessions(self, current_user: User, limit: int = 20, offset: int = 0) -> tuple[list[ChatSession], int]:
        self._ensure_tenant_scope(current_user)
        items = self.db.list_sessions_by_broker(current_user.id, current_user.tenant_id, limit=limit, offset=offset)
        total = self.db.count_sessions_by_broker(current_user.id, current_user.tenant_id)
        return items, total

    def get_session(self, current_user: User, session_id: int) -> ChatSession:
        session = self.db.find_session_by_id(session_id)
        if not session or session.tenant_id != current_user.tenant_id:
            raise ChatNotFoundError(session_id)
        self._enforce_ownership(current_user, session)
        return session

    def list_messages(self, current_user: User, session_id: int, limit: int = 20) -> list[ChatMessage]:
        session = self.get_session(current_user, session_id)
        _ = session
        return self.db.get_recent_messages(session_id, limit=limit)

    def append_message(self, current_user: User, payload: ChatMessageCreate) -> ChatMessage:
        session = self.get_session(current_user, payload.session_id)
        self._enforce_ownership(current_user, session)

        message = self.db.create(
            {
                "session_id": session.id,
                "sender_type": "user",
                "sender_user_id": current_user.id,
                "message_type": payload.message_type,
                "content": payload.content,
                "meta_data": payload.meta_data,
            }
        )
        self.db.commit()
        self.db.refresh(message)
        return message

    def _ensure_tenant_scope(self, user: User) -> None:
        if user.tenant_id is None:
            raise ChatForbiddenError("Tenant scope required")

    def _enforce_ownership(self, user: User, session: ChatSession) -> None:
        if user.role and user.role.code in ("TENANT_ADMIN", "SUPER_ADMIN"):
            return
        if session.broker_user_id != user.id:
            raise ChatForbiddenError()


def get_chat_service(db: ChatDatabaseService = Depends(build_chat_db)) -> ChatService:
    return ChatService(db)
