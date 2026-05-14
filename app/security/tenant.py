"""Tenant context helpers and request-level guards."""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import Select

from app.models.user import User
from app.security.exceptions import PermissionDeniedError


@dataclass(frozen=True)
class TenantContext:
    tenant_id: int
    user_id: int
    user_role: str | None = None

    @property
    def is_super_admin(self) -> bool:
        return self.user_role == "SUPER_ADMIN"


def resolve_tenant_context(current_user: User) -> TenantContext:
    tenant_id = current_user.tenant_id
    if tenant_id is None:
        raise PermissionDeniedError("Missing tenant context")
    return TenantContext(
        tenant_id=tenant_id,
        user_id=current_user.id,
        user_role=current_user.role.code if current_user.role else None,
    )


def require_same_tenant(current_user: User, tenant_id: int) -> None:
    if current_user.tenant_id is None:
        raise PermissionDeniedError("Missing tenant context")
    if current_user.tenant_id != tenant_id and (current_user.role.code if current_user.role else None) != "SUPER_ADMIN":
        raise PermissionDeniedError("Tenant scope mismatch")


def require_tenant_scope(current_user: User, tenant_id: int | None = None) -> TenantContext:
    role_code = current_user.role.code if current_user.role else None
    if role_code == "SUPER_ADMIN":
        return TenantContext(
            tenant_id=tenant_id if tenant_id is not None else (current_user.tenant_id or 0),
            user_id=current_user.id,
            user_role=role_code,
        )

    context = resolve_tenant_context(current_user)
    if tenant_id is not None and context.tenant_id != tenant_id:
        raise PermissionDeniedError("Tenant scope mismatch")
    return context


def scope_to_tenant(stmt: Select, model: type, tenant_id: int) -> Select:
    tenant_column = getattr(model, "tenant_id", None)
    if tenant_column is None:
        return stmt
    return stmt.where(tenant_column == tenant_id)
