"""Tenant-related FastAPI dependencies."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends

from app.api.dependencies.auth import CurrentUserDep
from app.core.security import AuthenticationError, PermissionDeniedError
from app.models.user import User


async def resolve_tenant_id(current_user: CurrentUserDep) -> int:
    tenant_id = current_user.tenant_id
    if tenant_id is None:
        raise AuthenticationError("Missing tenant context")
    return tenant_id


TenantIdDep = Annotated[int, Depends(resolve_tenant_id)]


def require_same_tenant(current_user: User, tenant_id: int) -> None:
    if current_user.tenant_id is None:
        raise AuthenticationError("Missing tenant context")
    if current_user.tenant_id != tenant_id and (current_user.role.code if current_user.role else None) != "SUPER_ADMIN":
        raise PermissionDeniedError("Tenant scope mismatch")
