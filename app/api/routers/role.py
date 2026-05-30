"""Role management endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

from app.api.dependencies.auth import CurrentUserDep, UserDbDep
from app.api.dependencies.rbac import permission_guard
from app.core.responses import BaseResponse
from app.models.user import Permission, Role, RolePermission, User
from app.schemas.role import RolePublic, PermissionPublic, RoleWithPermissions, PermissionResourcePublic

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


@role_router.get("", response_model=BaseResponse[list[RolePublic]], summary="List roles")
def list_roles(user_db: UserDbDep, current_user: User = Depends(permission_guard("role", "read"))) -> BaseResponse[list[RolePublic]]:
    stmt = select(Role)
    if current_user.tenant_id is not None:
        stmt = stmt.where(Role.tenant_id == current_user.tenant_id)
    stmt = stmt.order_by(Role.is_system.desc(), Role.code.asc())
    return BaseResponse(data=list(user_db.session.scalars(stmt).all()))


@role_router.get("/me", response_model=BaseResponse[dict], summary="Get current user's role context")
def get_my_role(user_db: UserDbDep, current_user: CurrentUserDep) -> BaseResponse[dict]:
    permissions = _load_permissions_for_role(user_db.session, current_user.role_id) if current_user.role_id else []
    return BaseResponse(data={
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "tenant_id": current_user.tenant_id,
        "status": current_user.status,
        "role_id": current_user.role_id,
        "role_code": current_user.role.code if current_user.role else None,
        "permissions": permissions,
    })


@role_router.get("/users/{user_id}", response_model=BaseResponse[dict], summary="Get a user's role context")
def get_user_role(user_id: int, user_db: UserDbDep, current_user: CurrentUserDep) -> BaseResponse[dict]:
    target_user = user_db.find_by_id(user_id)
    if not target_user or target_user.tenant_id != current_user.tenant_id:
        raise HTTPException(status_code=404, detail="User not found")
    if current_user.id != user_id and (not current_user.role or current_user.role.code not in ("TENANT_ADMIN", "SUPER_ADMIN")):
        raise HTTPException(status_code=403, detail="Forbidden")
    permissions = _load_permissions_for_role(user_db.session, target_user.role_id) if target_user.role_id else []
    return BaseResponse(data={
        "id": target_user.id,
        "email": target_user.email,
        "full_name": target_user.full_name,
        "tenant_id": target_user.tenant_id,
        "status": target_user.status,
        "role_id": target_user.role_id,
        "role_code": target_user.role.code if target_user.role else None,
        "permissions": permissions,
    })


def _load_full_permissions_for_role(session, role_id: int) -> list[Permission]:
    stmt = (
        select(Permission)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .where(RolePermission.role_id == role_id, RolePermission.effect == "allow")
        .order_by(Permission.resource.asc(), Permission.action.asc(), Permission.code.asc())
    )
    return list(session.scalars(stmt).all())


@role_router.get("/permissions", response_model=BaseResponse[list[RoleWithPermissions]], summary="Get all roles with permissions")
def list_roles_with_permissions(
    user_db: UserDbDep,
    current_user: User = Depends(permission_guard("role", "read")),
) -> BaseResponse[list[RoleWithPermissions]]:
    stmt = select(Role)
    if current_user.tenant_id is not None:
        stmt = stmt.where(Role.tenant_id == current_user.tenant_id)
    stmt = stmt.order_by(Role.is_system.desc(), Role.code.asc())
    roles = user_db.session.scalars(stmt).all()

    result = []
    for role in roles:
        perms = _load_full_permissions_for_role(user_db.session, role.id)
        role_data = RoleWithPermissions.model_validate(role)
        role_data.permissions = [PermissionPublic.model_validate(p) for p in perms]
        result.append(role_data)

    return BaseResponse(data=result)


@role_router.get("/{role_id}/permissions", response_model=BaseResponse[list[PermissionPublic]], summary="Get permissions of a specific role")
def get_role_permissions(
    role_id: int,
    user_db: UserDbDep,
    current_user: User = Depends(permission_guard("role", "read")),
) -> BaseResponse[list[PermissionPublic]]:
    role = user_db.session.get(Role, role_id)
    if not role or (current_user.tenant_id is not None and role.tenant_id != current_user.tenant_id):
        raise HTTPException(status_code=404, detail="Role not found")
    perms = _load_full_permissions_for_role(user_db.session, role_id)
    return BaseResponse(data=perms)


@role_router.get("/permissions/metadata", response_model=BaseResponse[list[PermissionResourcePublic]], summary="Get all available permission resources and actions")
def get_permissions_metadata(
    user_db: UserDbDep,
    current_user: User = Depends(permission_guard("role", "read")),
) -> BaseResponse[list[PermissionResourcePublic]]:
    stmt = select(Permission).order_by(Permission.resource.asc(), Permission.action.asc())
    permissions = user_db.session.scalars(stmt).all()
    
    # Group permissions by resource
    resource_map: dict[str, list[str]] = {}
    for p in permissions:
        if p.resource not in resource_map:
            resource_map[p.resource] = []
        if p.action not in resource_map[p.resource]:
            resource_map[p.resource].append(p.action)
            
    result = [
        PermissionResourcePublic(key=res, actions=acts)
        for res, acts in resource_map.items()
    ]
    return BaseResponse(data=result)


@role_router.get("/{role_id}", response_model=BaseResponse[RolePublic], summary="Get role by id")
def get_role(role_id: int, user_db: UserDbDep, current_user: User = Depends(permission_guard("role", "read"))) -> BaseResponse[RolePublic]:
    role = user_db.session.get(Role, role_id)
    if not role or role.tenant_id != current_user.tenant_id:
        raise HTTPException(status_code=404, detail="Role not found")
    return BaseResponse(data=role)
