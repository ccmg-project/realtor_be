"""Shared authz guards for ownership and RBAC dependency glue."""
from __future__ import annotations

from app.models.user import User


def can_access_own_resource(*, current_user: User, owner_user_id: int | None) -> bool:
    if current_user.role and current_user.role.code == "SUPER_ADMIN":
        return True
    return owner_user_id is not None and current_user.id == owner_user_id
