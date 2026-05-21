"""User management API routes."""
from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, Query, UploadFile

from app.api.dependencies.rbac import permission_guard
from app.api.dependencies.tenant import get_tenant_context
from app.core.responses import BaseResponse
from app.models.user import User
from app.schemas.user import (
    UserCreate,
    UserImportResponse,
    UserListResponse,
    UserPublic,
    UserUpdate,
)
from app.services.user import UserService, get_user_service

user_router = APIRouter(prefix="/users", tags=["users"], dependencies=[Depends(get_tenant_context)])


@user_router.get("", response_model=BaseResponse[UserListResponse], summary="List users in tenant")
def list_users(
    current_user: User = Depends(permission_guard("user", "read")),
    service: UserService = Depends(get_user_service),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> BaseResponse[UserListResponse]:
    items, total = service.list_users(current_user=current_user, limit=limit, offset=offset)
    return BaseResponse[UserListResponse](
        data=UserListResponse(
            items=[UserPublic.model_validate(u, from_attributes=True) for u in items],
            total=total,
            limit=limit,
            offset=offset,
        ),
    )


@user_router.post("", response_model=BaseResponse[UserPublic], summary="Create new user")
def create_user(
    payload: UserCreate,
    current_user: User = Depends(permission_guard("user", "create")),
    service: UserService = Depends(get_user_service),
) -> BaseResponse[UserPublic]:
    user = service.create_user(current_user, payload)
    return BaseResponse(data=UserPublic.model_validate(user, from_attributes=True))


@user_router.post("/import-excel", response_model=BaseResponse[UserImportResponse], summary="Import users from Excel file")
def import_users_excel(
    file: UploadFile = File(...),
    current_user: User = Depends(permission_guard("user", "create")),
    service: UserService = Depends(get_user_service),
) -> BaseResponse[UserImportResponse]:
    suffix = Path(file.filename or "import-users.xlsx").suffix or ".xlsx"
    tmp_path = Path(tempfile.mkstemp(suffix=suffix)[1])
    try:
        with tmp_path.open("wb") as tmp:
            tmp.write(file.file.read())
        return BaseResponse(data=service.import_users_from_excel(current_user, tmp_path))
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except PermissionError:
            pass


@user_router.get("/{user_id}", response_model=BaseResponse[UserPublic], summary="Get user detail")
def get_user(
    user_id: int,
    current_user: User = Depends(permission_guard("user", "read")),
    service: UserService = Depends(get_user_service),
) -> BaseResponse[UserPublic]:
    user = service.get_user(current_user, user_id)
    return BaseResponse(data=UserPublic.model_validate(user, from_attributes=True))


@user_router.patch("/{user_id}", response_model=BaseResponse[UserPublic], summary="Update user info")
def update_user(
    user_id: int,
    payload: UserUpdate,
    current_user: User = Depends(permission_guard("user", "update")),
    service: UserService = Depends(get_user_service),
) -> BaseResponse[UserPublic]:
    user = service.update_user(current_user, user_id, payload)
    return BaseResponse(data=UserPublic.model_validate(user, from_attributes=True))


@user_router.delete("/{user_id}", response_model=BaseResponse[UserPublic], summary="Soft delete user")
def delete_user(
    user_id: int,
    current_user: User = Depends(permission_guard("user", "delete")),
    service: UserService = Depends(get_user_service),
) -> BaseResponse[UserPublic]:
    user = service.delete_user(current_user, user_id)
    return BaseResponse(data=UserPublic.model_validate(user, from_attributes=True))
