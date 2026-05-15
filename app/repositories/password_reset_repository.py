"""Password reset token persistence helpers."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.service import DatabaseService
from app.database.session import get_db
from app.models.password_reset import PasswordResetToken
from app.models.user import User
from app.security.auth import create_token, hash_value


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class PasswordResetDatabaseService(DatabaseService):
    def revoke_active_for_user(self, user_id: int) -> int:
        now = _utcnow_naive()
        stmt = select(PasswordResetToken).where(
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > now,
        )
        rows = list(self.session.scalars(stmt).all())
        for row in rows:
            row.used_at = now
        if rows:
            self.flush()
        return len(rows)

    def create_token(self, user: User, *, expires_minutes: int | None = None) -> tuple[PasswordResetToken, str]:
        raw_token = create_token("reset")
        ttl_minutes = 30 if expires_minutes is None else expires_minutes
        token_row = PasswordResetToken(
            user_id=user.id,
            tenant_id=user.tenant_id,
            token_hash=hash_value(raw_token),
            expires_at=_utcnow_naive() + timedelta(minutes=ttl_minutes),
        )
        self.create(token_row)
        return token_row, raw_token

    def find_active_by_token(self, token: str) -> PasswordResetToken | None:
        token_hash = hash_value(token)
        stmt = select(PasswordResetToken).where(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > _utcnow_naive(),
        )
        return self.session.scalars(stmt).first()

    def mark_used(self, token: str) -> None:
        row = self.find_active_by_token(token)
        if row is not None:
            row.used_at = _utcnow_naive()
            self.flush()


def build_password_reset_db(session: Session = Depends(get_db)) -> PasswordResetDatabaseService:
    return PasswordResetDatabaseService(session)
