"""Role management endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

from app.api.dependencies.auth import CurrentUserDep, UserDbDep
from app.api.dependencies.rbac import permission_guard
from app.models.user import Permission, Role, RolePermission, User
from app.schemas.role import RolePublic

role_router = APIRouter(prefix="/roles", tags=["roles"])


def _load_permissions_for_role(session, role_id: int) -> list[dict[str, str]]:
    stmt = (
        select(Permission.code, Permission.resource, Permission.action)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .where(RolePermission.role_id == role_id, RolePermission.effect == "allow")
        .order_by(Permission.resource.asc(), Permission.action.asc(), Permission.code.asc())
    )
    rows = session.execute(stmt).all()
    return [
        {"code": code, "resource": resource, "action": action}
        for code, resource, action in rows
    ]


@role_router.get("", response_model=list[RolePublic], summary="List roles")
def list_roles(user_db: UserDbDep, current_user: User = Depends(permission_guard("role", "read"))) -> list[RolePublic]:
    stmt = select(Role).where(Role.tenant_id == current_user.tenant_id)
    stmt = stmt.order_by(Role.is_system.desc(), Role.code.asc())
    return list(user_db.session.scalars(stmt).all())


@role_router.get("/me", summary="Get current user's role context")
def get_my_role(user_db: UserDbDep, current_user: CurrentUserDep) -> dict:
    permissions = _load_permissions_for_role(user_db.session, current_user.role_id) if current_user.role_id else []
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "tenant_id": current_user.tenant_id,
        "status": current_user.status,
        "role_id": current_user.role_id,
        "role_code": current_user.role.code if current_user.role else None,
        "permissions": permissions,
    }


@role_router.get("/users/{user_id}", summary="Get a user's role context")
def get_user_role(user_id: int, user_db: UserDbDep, current_user: CurrentUserDep) -> dict:
    target_user = user_db.find_by_id(user_id)
    if not target_user or target_user.tenant_id != current_user.tenant_id:
        raise HTTPException(status_code=404, detail="User not found")
    if current_user.id != user_id and (not current_user.role or current_user.role.code not in ("TENANT_ADMIN", "SUPER_ADMIN")):
        raise HTTPException(status_code=403, detail="Forbidden")
    permissions = _load_permissions_for_role(user_db.session, target_user.role_id) if target_user.role_id else []
    return {
        "id": target_user.id,
        "email": target_user.email,
        "full_name": target_user.full_name,
        "tenant_id": target_user.tenant_id,
        "status": target_user.status,
        "role_id": target_user.role_id,
        "role_code": target_user.role.code if target_user.role else None,
        "permissions": permissions,
    }


@role_router.get("/{role_id}", response_model=RolePublic, summary="Get role by id")
def get_role(role_id: int, user_db: UserDbDep, current_user: User = Depends(permission_guard("role", "read"))) -> RolePublic:
    role = user_db.session.get(Role, role_id)
    if not role or role.tenant_id != current_user.tenant_id:
        raise HTTPException(status_code=404, detail="Role not found")
    return role
