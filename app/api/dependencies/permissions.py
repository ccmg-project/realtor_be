"""Permission-related FastAPI dependencies."""
from __future__ import annotations

from typing import Annotated, Callable

from fastapi import Depends

from app.api.dependencies.auth import CurrentUserDep
from app.models.user import User
from app.policies.access import can_access, require_permission
from app.repositories.permission_repository import PermissionDatabaseService, build_permission_db

PermissionDbDep = Annotated[PermissionDatabaseService, Depends(build_permission_db)]


def permission_guard(resource: str, action: str) -> Callable[[PermissionDbDep, CurrentUserDep], User]:
    async def _guard(permission_db: PermissionDbDep, current_user: CurrentUserDep) -> User:
        require_permission(permission_db, user=current_user, resource=resource, action=action, tenant_id=current_user.tenant_id)
        return current_user

    return _guard


def permission_allowed(permission_db: PermissionDbDep, current_user: CurrentUserDep, resource: str, action: str) -> bool:
    return can_access(permission_db, user=current_user, resource=resource, action=action, tenant_id=current_user.tenant_id)
