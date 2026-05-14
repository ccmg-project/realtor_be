"""Tenant-related FastAPI dependencies."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends

from app.api.dependencies.auth import CurrentUserDep
from app.models.user import User
from app.security.exceptions import AuthenticationError, PermissionDeniedError
from app.security.tenant import TenantContext, require_tenant_scope, resolve_tenant_context


async def get_tenant_context(current_user: CurrentUserDep) -> TenantContext:
    return require_tenant_scope(current_user)


TenantContextDep = Annotated[TenantContext, Depends(get_tenant_context)]


async def resolve_tenant_id(current_user: CurrentUserDep) -> int:
    return resolve_tenant_context(current_user).tenant_id


TenantIdDep = Annotated[int, Depends(resolve_tenant_id)]


def require_same_tenant(current_user: User, tenant_id: int) -> None:
    try:
        require_tenant_scope(current_user, tenant_id)
    except PermissionDeniedError as exc:
        raise AuthenticationError("Tenant scope mismatch") from exc
