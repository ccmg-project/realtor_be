"""Chat business logic service."""
from __future__ import annotations

from fastapi import Depends

from app.models.chat import ChatMessage, ChatSession
from app.models.user import User
from app.orchestrator.llm_orchestrator import ChatOrchestrator
from app.repositories.audit_repository import AuditDatabaseService, build_audit_db
from app.repositories.chat_repository import ChatDatabaseService, build_chat_db
from app.schemas.chat import ChatMessageCreate, ChatSessionCreate
from app.security.exceptions import ChatForbiddenError, ChatNotFoundError, ChatValidationError
from app.services.client import ClientService, get_client_service
from app.services.search import SearchService, get_search_service


class ChatService:
    """Service layer for chat session lifecycle and chat agent orchestration."""

    def __init__(self, db: ChatDatabaseService, client_service: ClientService, search_service: SearchService, audit_db: AuditDatabaseService | None = None) -> None:
        self.db = db
        self.client_service = client_service
        self.search_service = search_service
        self.audit_db = audit_db
        self.orchestrator = ChatOrchestrator(self, client_service, search_service)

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

    def get_session_by_scope(self, tenant_id: int, broker_user_id: int, session_id: int) -> ChatSession:
        session = self.db.find_session_by_id(session_id)
        if not session or session.tenant_id != tenant_id or session.broker_user_id != broker_user_id:
            raise ChatNotFoundError(session_id)
        return session

    def list_messages(self, current_user: User, session_id: int, limit: int = 20) -> list[ChatMessage]:
        self.get_session(current_user, session_id)
        return self.db.get_recent_messages(session_id, limit=limit)

    def append_message(self, current_user: User, payload: ChatMessageCreate) -> ChatMessage:
        session = self.get_session(current_user, payload.session_id)
        self._enforce_ownership(current_user, session)
        message = self._create_user_message(current_user, session.id, payload)
        self.db.commit()
        self.db.refresh(message)
        return message

    def orchestrate_message(self, current_user: User, payload: ChatMessageCreate) -> ChatMessage:
        session = self.get_session(current_user, payload.session_id)
        self._enforce_ownership(current_user, session)
        user_message = self._create_user_message(current_user, session.id, payload)
        self.db.commit()
        self.db.refresh(user_message)
        response_state = self.orchestrator.process_message(
            session_id=session.id,
            message_text=user_message.content,
            current_user=current_user,
        )
        assistant_message = self.db.create(
            {
                "session_id": session.id,
                "sender_type": "assistant",
                "sender_user_id": current_user.id,
                "message_type": "text",
                "content": response_state.response_text,
                "meta_data": response_state.trace_meta,
            }
        )
        self.db.commit()
        self.db.refresh(assistant_message)
        return assistant_message

    def _create_user_message(self, current_user: User, session_id: int, payload: ChatMessageCreate) -> ChatMessage:
        return self.db.create(
            {
                "session_id": session_id,
                "sender_type": "user",
                "sender_user_id": current_user.id,
                "message_type": payload.message_type,
                "content": payload.content,
                "meta_data": payload.meta_data,
            }
        )

    def _ensure_tenant_scope(self, user: User) -> None:
        if user.tenant_id is None:
            raise ChatForbiddenError("Tenant scope required")

    def _enforce_ownership(self, user: User, session: ChatSession) -> None:
        if user.role and user.role.code in ("TENANT_ADMIN", "SUPER_ADMIN"):
            return
        if session.broker_user_id != user.id:
            raise ChatForbiddenError()


def get_chat_service(
    db: ChatDatabaseService = Depends(build_chat_db),
    client_service: ClientService = Depends(get_client_service),
    search_service: SearchService = Depends(get_search_service),
    audit_db: AuditDatabaseService = Depends(build_audit_db),
) -> ChatService:
    return ChatService(db, client_service, search_service, audit_db)
