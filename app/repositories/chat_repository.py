"""Chat / Conversation domain DAO — chat_sessions, chat_messages."""
from __future__ import annotations

from fastapi import Depends
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.database.base import DatabaseService, get_db
from app.models.chat import ChatMessage, ChatSession


class ChatDatabaseService(DatabaseService):
    """Thao tác DB cho domain: chat_sessions, chat_messages."""

    def create(self, data: dict) -> ChatSession | ChatMessage:
        if "session_id" in data:
            message = ChatMessage(**data)
            self.session.add(message)
            self.flush()
            return message

        session = ChatSession(**data)
        self.session.add(session)
        self.flush()
        return session

    def find_session_by_id(self, session_id: int) -> ChatSession | None:
        return self.session.get(ChatSession, session_id)

    def find_active_session(self, session_id: int, tenant_id: int) -> ChatSession | None:
        stmt = select(ChatSession).where(
            ChatSession.id == session_id,
            ChatSession.tenant_id == tenant_id,
            ChatSession.status == "active",
        ).limit(1)
        return self.session.scalars(stmt).first()

    def count_sessions_by_broker(self, broker_user_id: int, tenant_id: int) -> int:
        stmt = select(func.count()).select_from(ChatSession).where(
            ChatSession.broker_user_id == broker_user_id,
            ChatSession.tenant_id == tenant_id,
        )
        return int(self.session.scalar(stmt) or 0)

    def list_sessions_by_broker(
        self,
        broker_user_id: int,
        tenant_id: int,
        limit: int = 20,
        offset: int = 0,
    ) -> list[ChatSession]:
        stmt = (
            select(ChatSession)
            .where(
                ChatSession.broker_user_id == broker_user_id,
                ChatSession.tenant_id == tenant_id,
            )
            .order_by(ChatSession.updated_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self.session.scalars(stmt).all())

    def get_recent_messages(self, session_id: int, limit: int = 20) -> list[ChatMessage]:
        """Lấy N tin nhắn gần nhất của session, sắp xếp cũ → mới."""
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(limit)
        )
        messages = list(self.session.scalars(stmt).all())
        return list(reversed(messages))

    def count_messages_since_summary(self, session_id: int, summary_cursor_id: int) -> int:
        """Count unread chat messages after the summary cursor."""
        stmt = (
            select(func.count())
            .select_from(ChatMessage)
            .where(
                ChatMessage.session_id == session_id,
                ChatMessage.id > summary_cursor_id,
            )
        )
        return int(self.session.scalar(stmt) or 0)

    def get_messages_since_cursor(self, session_id: int, summary_cursor_id: int) -> list[ChatMessage]:
        """Get all messages after the cursor, ordered oldest to newest."""
        stmt = (
            select(ChatMessage)
            .where(
                ChatMessage.session_id == session_id,
                ChatMessage.id > summary_cursor_id,
            )
            .order_by(ChatMessage.created_at.asc())
        )
        return list(self.session.scalars(stmt).all())

    def get_last_message_in_session(self, session_id: int) -> ChatMessage | None:
        """Lấy tin nhắn mới nhất trong session."""
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.id.desc())
            .limit(1)
        )
        return self.session.scalars(stmt).first()

    def update_summary(self, chat_session: ChatSession, summary_text: dict | None) -> ChatSession:
        chat_session.summary_text = summary_text
        self.flush()
        return chat_session

    def soft_delete_session(self, session: ChatSession) -> None:
        """Soft delete a session."""
        session.status = "deleted"
        self.flush()

    def delete_messages_by_session(self, session_id: int) -> None:
        """Delete all messages in a session."""
        stmt = delete(ChatMessage).where(ChatMessage.session_id == session_id)
        self.session.execute(stmt)
        self.flush()


def build_chat_db(session: Session = Depends(get_db)) -> ChatDatabaseService:
    return ChatDatabaseService(session)
