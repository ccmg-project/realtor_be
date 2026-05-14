"""Session domain DAO — user_sessions, refresh tokens."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.service import DatabaseService
from app.database.session import get_db
from app.security.auth import hash_value
from app.models.user import User, UserSession


class SessionDatabaseService(DatabaseService):
    """Thao tác DB cho domain: user_sessions, refresh tokens."""

    def create_session(self, user: User, refresh_token: str, expires_days: int = 7) -> UserSession:
        user_session = UserSession(
            user_id=user.id,
            tenant_id=user.tenant_id,
            refresh_token_hash=hash_value(refresh_token),
            expires_at=datetime.now(timezone.utc) + timedelta(days=expires_days),
        )
        return self.create(user_session)

    def find_active_by_token(self, refresh_token: str) -> UserSession | None:
        token_hash = hash_value(refresh_token)
        stmt = select(UserSession).where(
            UserSession.refresh_token_hash == token_hash,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > datetime.now(timezone.utc),
        )
        return self.session.scalars(stmt).first()

    def get_user_by_refresh_token(self, refresh_token: str) -> User | None:
        user_session = self.find_active_by_token(refresh_token)
        if user_session is None:
            return None
        return self.session.get(User, user_session.user_id)

    def revoke(self, refresh_token: str) -> None:
        token_hash = hash_value(refresh_token)
        stmt = select(UserSession).where(UserSession.refresh_token_hash == token_hash).limit(1)
        user_session = self.session.scalars(stmt).first()
        if user_session is not None:
            user_session.revoked_at = datetime.now(timezone.utc)
            self.flush()

    def revoke_all_for_user(self, user_id: int) -> None:
        stmt = select(UserSession).where(
            UserSession.user_id == user_id,
            UserSession.revoked_at.is_(None),
        )
        sessions = list(self.session.scalars(stmt).all())
        now = datetime.now(timezone.utc)
        for s in sessions:
            s.revoked_at = now
        self.flush()


def build_session_db(session: Session = Depends(get_db)) -> SessionDatabaseService:
    return SessionDatabaseService(session)
