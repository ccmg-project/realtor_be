"""Shared database service with auth-focused helpers."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import DatabaseService, get_db
from app.repositories.models import Permission, Role, RolePermission, Tenant, User, UserSession
from app.core.security import hash_value


class AuthDatabaseService(DatabaseService):
    def find_user_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email).limit(1)
        return self.session.scalars(stmt).first()

    def find_user_by_id(self, user_id: int) -> User | None:
        return self.session.get(User, user_id)

    def find_tenant_by_slug(self, slug: str) -> Tenant | None:
        stmt = select(Tenant).where(Tenant.slug == slug).limit(1)
        return self.session.scalars(stmt).first()

    def find_role_by_code(self, tenant_id: int | None, code: str) -> Role | None:
        stmt = select(Role).where(Role.tenant_id == tenant_id, Role.code == code).limit(1)
        return self.session.scalars(stmt).first()

    def create_user_session(self, user: User, refresh_token: str, expires_days: int = 7) -> UserSession:
        session = UserSession(
            user_id=user.id,
            tenant_id=user.tenant_id,
            refresh_token_hash=hash_value(refresh_token),
            expires_at=datetime.now(timezone.utc) + timedelta(days=expires_days),
        )
        return self.create(session)

    def get_user_by_refresh_token(self, refresh_token: str) -> User | None:
        token_hash = hash_value(refresh_token)
        stmt = select(UserSession).where(
            UserSession.refresh_token_hash == token_hash,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > datetime.now(timezone.utc),
        )
        user_session = self.session.scalars(stmt).first()
        if user_session is None:
            return None
        return self.find_user_by_id(user_session.user_id)

    def revoke_refresh_token(self, refresh_token: str) -> None:
        token_hash = hash_value(refresh_token)
        stmt = select(UserSession).where(UserSession.refresh_token_hash == token_hash).limit(1)
        user_session = self.session.scalars(stmt).first()
        if user_session is not None:
            user_session.revoked_at = datetime.now(timezone.utc)
            self.flush()

    def list_permissions_for_role(self, role_id: int) -> list[Permission]:
        stmt = (
            select(Permission)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .where(RolePermission.role_id == role_id, RolePermission.effect == "allow")
        )
        return list(self.session.scalars(stmt).all())


def build_auth_database_service(session: Session = Depends(get_db)) -> AuthDatabaseService:
    return AuthDatabaseService(session)
