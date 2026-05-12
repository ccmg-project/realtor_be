"""Auth endpoints for Task 2.1 and password reset flows."""
from fastapi import APIRouter, Depends

from app.api.dependencies.auth import (
    CurrentUserDep,
    PasswordResetDbDep,
    RefreshTokenDep,
    SessionDbDep,
    UserDbDep,
)
from app.api.dependencies.permissions import permission_guard
from app.models.user import User
from app.core.openapi import COMMON_ERROR_RESPONSES
from app.core.security import AuthenticationError, PermissionDeniedError
from app.schemas.auth import LoginRequest, LoginResponse
from app.schemas.password_reset import ForgotPasswordRequest, ForgotPasswordResponse, ResetPasswordRequest, ResetPasswordResponse
from app.schemas.user import UserPublic
from app.services.auth import AuthService

auth_router = APIRouter(prefix="/auth", tags=["auth"])


@auth_router.post(
    "/login",
    response_model=LoginResponse,
    summary="Login with email and password",
    responses={401: COMMON_ERROR_RESPONSES[401]},
)
def login(payload: LoginRequest, user_db: UserDbDep, session_db: SessionDbDep) -> LoginResponse:
    service = AuthService(user_db, session_db)
    return service.login(payload.email, payload.password)


@auth_router.post(
    "/refresh",
    response_model=LoginResponse,
    summary="Refresh access token using Swagger Authorize",
    responses=COMMON_ERROR_RESPONSES,
    openapi_extra={"security": [{"RefreshTokenAuth": []}]},
)
def refresh(user_db: UserDbDep, session_db: SessionDbDep, refresh_token: RefreshTokenDep) -> LoginResponse:
    if not refresh_token:
        raise AuthenticationError("Missing refresh token")
    service = AuthService(user_db, session_db)
    return service.refresh(refresh_token)


@auth_router.post(
    "/logout",
    summary="Logout using Swagger Authorize",
    responses=COMMON_ERROR_RESPONSES,
    openapi_extra={"security": [{"RefreshTokenAuth": []}]},
)
def logout(user_db: UserDbDep, session_db: SessionDbDep, refresh_token: RefreshTokenDep) -> dict[str, str]:
    if not refresh_token:
        raise AuthenticationError("Missing refresh token")
    service = AuthService(user_db, session_db)
    service.logout(refresh_token)
    return {"message": "logged out"}


@auth_router.post(
    "/forgot-password",
    response_model=ForgotPasswordResponse,
    summary="Request a password reset email",
    responses=COMMON_ERROR_RESPONSES,
)
def forgot_password(payload: ForgotPasswordRequest, user_db: UserDbDep, password_reset_db: PasswordResetDbDep) -> ForgotPasswordResponse:
    service = AuthService(user_db, password_reset_db=password_reset_db)
    return service.forgot_password(payload.email)


@auth_router.post(
    "/reset-password",
    response_model=ResetPasswordResponse,
    summary="Reset password using a valid reset token",
    responses=COMMON_ERROR_RESPONSES,
)
def reset_password(payload: ResetPasswordRequest, user_db: UserDbDep, password_reset_db: PasswordResetDbDep, session_db: SessionDbDep) -> ResetPasswordResponse:
    service = AuthService(user_db, session_db=session_db, password_reset_db=password_reset_db)
    return service.reset_password(payload.token, payload.new_password.get_secret_value())


@auth_router.get(
    "/me",
    response_model=UserPublic,
    summary="Get current user from Swagger Authorize",
    responses=COMMON_ERROR_RESPONSES,
    openapi_extra={"security": [{"BearerAuth": []}]},
)
def me(current_user: CurrentUserDep) -> UserPublic:
    return UserPublic(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        tenant_id=current_user.tenant_id,
        status=current_user.status,
    )


@auth_router.get(
    "/me/permission-check",
    summary="Demo endpoint for permission guard",
    responses={
        200: {"description": "Permission granted"},
        401: COMMON_ERROR_RESPONSES[401],
        403: COMMON_ERROR_RESPONSES[403],
    },
)
def me_permission_check(current_user: User = Depends(permission_guard("user", "read"))) -> dict[str, str]:
    return {"message": f"permission granted for {current_user.email}"}


@auth_router.get(
    "/me/owner-check",
    summary="Demo endpoint for ownership check",
    responses={
        200: {"description": "Ownership granted"},
        401: COMMON_ERROR_RESPONSES[401],
        403: COMMON_ERROR_RESPONSES[403],
    },
)
def me_owner_check(current_user: CurrentUserDep, owner_user_id: int) -> dict[str, str]:
    from app.policies.access import can_access_own_resource

    if not can_access_own_resource(current_user=current_user, owner_user_id=owner_user_id):
        raise PermissionDeniedError("Not enough permissions")
    return {"message": f"ownership granted for {current_user.email}"}
