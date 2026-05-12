"""Permission domain DAO — permissions, role_permissions."""
from __future__ import annotations

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import DatabaseService, get_db
from app.models.user import Permission, RolePermission


class PermissionDatabaseService(DatabaseService):
    """DB operations for permissions and role_permissions."""

    def list_for_role(self, role_id: int, effect: str = "allow") -> list[Permission]:
        stmt = (
            select(Permission)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .where(RolePermission.role_id == role_id, RolePermission.effect == effect)
        )
        return list(self.session.scalars(stmt).all())

    def find_by_code(self, code: str) -> Permission | None:
        stmt = select(Permission).where(Permission.code == code).limit(1)
        return self.session.scalars(stmt).first()

    def has_permission(self, role_id: int, permission_code: str) -> bool:
        stmt = (
            select(RolePermission)
            .join(Permission, Permission.id == RolePermission.permission_id)
            .where(
                RolePermission.role_id == role_id,
                RolePermission.effect == "allow",
                Permission.code == permission_code,
            )
        )
        return self.session.scalars(stmt).first() is not None

    def seed_permission_codes(self) -> list[str]:
        return [
            "auth.read",
            "auth.update",
            "listing.read",
            "listing.create",
            "listing.update",
            "listing.delete",
            "client.read",
            "client.create",
            "client.update",
            "client.delete",
            "search.read",
            "search.create",
            "chat.read",
            "chat.create",
            "policy.read",
            "policy.create",
            "policy.update",
            "policy.delete",
        ]



def build_permission_db(session: Session = Depends(get_db)) -> PermissionDatabaseService:
    return PermissionDatabaseService(session)
