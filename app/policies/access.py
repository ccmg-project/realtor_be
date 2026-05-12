"""Reusable role-based and policy-based access control helpers."""
from __future__ import annotations

from dataclasses import dataclass

from app.core.security import AuthenticationError, PermissionDeniedError
from app.models.user import User
from app.repositories.permission_repository import PermissionDatabaseService


MVP_ROLE_PERMISSION_MAP: dict[str, set[str]] = {
    "SUPER_ADMIN": {"*"},
    "TENANT_ADMIN": {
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
    },
    "BROKER": {
        "auth.read",
        "listing.read",
        "listing.create",
        "listing.update",
        "client.read",
        "client.create",
        "client.update",
        "search.read",
        "search.create",
        "chat.read",
        "chat.create",
    },
}


@dataclass(frozen=True)
class AccessContext:
    user: User
    resource: str
    action: str
    tenant_id: int | None = None


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    reason: str | None = None


_ROLE_SCOPE_WILDCARD = "*"


def permission_code(resource: str, action: str) -> str:
    return f"{resource}.{action}"


def can_access_own_resource(*, current_user: User, owner_user_id: int | None) -> bool:
    if current_user.role and current_user.role.code == "SUPER_ADMIN":
        return True
    return owner_user_id is not None and current_user.id == owner_user_id


def _user_role_code(user: User) -> str | None:
    return user.role.code if user.role else None


def _user_permission_codes(permission_db: PermissionDatabaseService, user: User) -> set[str]:
    if user.role_id is None:
        return set()
    return {permission.code for permission in permission_db.list_for_role(user.role_id)}


def _required_permission(context: AccessContext) -> str:
    return permission_code(context.resource, context.action)


def _is_tenant_scoped(user: User, tenant_id: int | None) -> bool:
    if tenant_id is None:
        return True
    return user.tenant_id == tenant_id or user.tenant_id is None


def evaluate_policy(permission_db: PermissionDatabaseService, context: AccessContext) -> PolicyDecision:
    user = context.user
    if user is None:
        return PolicyDecision(False, "Unauthenticated")

    if not _is_tenant_scoped(user, context.tenant_id):
        return PolicyDecision(False, "Tenant scope mismatch")

    role_code = _user_role_code(user)
    if role_code in {"SUPER_ADMIN", "TENANT_ADMIN"}:
        return PolicyDecision(True)

    permission_codes = _user_permission_codes(permission_db, user)
    required_code = _required_permission(context)
    if required_code in permission_codes:
        return PolicyDecision(True)

    role_scope_permissions = MVP_ROLE_PERMISSION_MAP.get(role_code or "", set())
    if required_code in role_scope_permissions or f"{context.resource}.*" in role_scope_permissions:
        return PolicyDecision(True)

    if _ROLE_SCOPE_WILDCARD in permission_codes or f"{context.resource}.*" in permission_codes:
        return PolicyDecision(True)

    return PolicyDecision(False, f"Missing permission: {required_code}")


def require_permission(permission_db: PermissionDatabaseService, *, user: User | None, resource: str, action: str, tenant_id: int | None = None) -> None:
    if user is None:
        raise AuthenticationError("Missing authenticated user")

    decision = evaluate_policy(
        permission_db,
        AccessContext(user=user, resource=resource, action=action, tenant_id=tenant_id),
    )
    if not decision.allowed:
        raise PermissionDeniedError(decision.reason or "Not enough permissions")


def can_access(permission_db: PermissionDatabaseService, *, user: User, resource: str, action: str, tenant_id: int | None = None) -> bool:
    return evaluate_policy(
        permission_db,
        AccessContext(user=user, resource=resource, action=action, tenant_id=tenant_id),
    ).allowed
