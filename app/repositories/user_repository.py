"""User domain DAO — users, roles, tenants."""
from __future__ import annotations

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import DatabaseService, get_db
from app.models.user import Role, Tenant, User


class UserDatabaseService(DatabaseService):
    """Thao tác DB cho domain: users, roles, tenants."""

    def create_user(
        self,
        *,
        email: str,
        password_hash: str,
        full_name: str,
        tenant_id: int | None = None,
        role_id: int | None = None,
        status: str = "active",
    ) -> User:
        user = User(
            email=email,
            password_hash=password_hash,
            full_name=full_name,
            tenant_id=tenant_id,
            role_id=role_id,
            status=status,
        )
        return self.create(user)

    def find_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email).limit(1)
        return self.session.scalars(stmt).first()

    def find_by_id(self, user_id: int) -> User | None:
        return self.session.get(User, user_id)

    def find_active_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email, User.status == "active").limit(1)
        return self.session.scalars(stmt).first()

    def find_role_by_code(self, tenant_id: int | None, code: str) -> Role | None:
        stmt = select(Role).where(Role.tenant_id == tenant_id, Role.code == code).limit(1)
        return self.session.scalars(stmt).first()

    def find_tenant_by_slug(self, slug: str) -> Tenant | None:
        stmt = select(Tenant).where(Tenant.slug == slug).limit(1)
        return self.session.scalars(stmt).first()

    def find_tenant_by_id(self, tenant_id: int) -> Tenant | None:
        return self.session.get(Tenant, tenant_id)

    def list_users_by_tenant(self, tenant_id: int, limit: int = 50, offset: int = 0) -> list[User]:
        stmt = (
            select(User)
            .where(User.tenant_id == tenant_id, User.deleted_at.is_(None))
            .offset(offset)
            .limit(limit)
        )
        return list(self.session.scalars(stmt).all())


def build_user_db(session: Session = Depends(get_db)) -> UserDatabaseService:
    return UserDatabaseService(session)
