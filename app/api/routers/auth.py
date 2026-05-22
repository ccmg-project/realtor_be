"""Auth endpoints for Task 2.1 and password reset flows."""
from fastapi import APIRouter, Depends, Request, Response

from app.api.dependencies.auth import CurrentUserDep, PasswordResetDbDep, SessionDbDep, UserDbDep
from app.api.dependencies.rbac import permission_guard
from app.core.openapi import COMMON_ERROR_RESPONSES
from app.core.responses import BaseResponse
from app.models.user import User
from app.schemas.auth import LoginRequest, LoginResponse, RegisterRequest, RegisterResponse
from app.schemas.password_reset import ChangePasswordRequest, ChangePasswordResponse, ForgotPasswordRequest, ForgotPasswordResponse, ResetPasswordRequest, ResetPasswordResponse
from app.schemas.user import UserPublic
from app.security.exceptions import AuthenticationError, PermissionDeniedError
from app.services.auth import AuthService

auth_router = APIRouter(prefix="/auth", tags=["auth"])


@auth_router.post(
    "/register",
    response_model=BaseResponse[RegisterResponse],
    summary="Create a simple user account",
    responses=COMMON_ERROR_RESPONSES,
)
def register(payload: RegisterRequest, user_db: UserDbDep) -> BaseResponse[RegisterResponse]:
    service = AuthService(user_db)
    return BaseResponse(data=service.register(payload.email, payload.password, payload.full_name))


@auth_router.post(
    "/login",
    response_model=BaseResponse[LoginResponse],
    summary="Login with email and password",
    responses={401: COMMON_ERROR_RESPONSES[401]},
)
def login(
    payload: LoginRequest,
    response: Response,
    user_db: UserDbDep,
    session_db: SessionDbDep,
) -> BaseResponse[LoginResponse]:
    service = AuthService(user_db, session_db=session_db)
    result = service.login(payload.email, payload.password)
    response.set_cookie(
        key="refresh_token",
        value=result.tokens.refresh_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=result.tokens.expires_in,
        path="/",
    )
    return BaseResponse(data=result)


@auth_router.post(
    "/refresh",
    response_model=BaseResponse[LoginResponse],
    summary="Refresh access token using refresh token cookie",
    responses=COMMON_ERROR_RESPONSES,
    openapi_extra={"security": []},
)
def refresh(
    response: Response,
    request: Request,
    user_db: UserDbDep,
    session_db: SessionDbDep,
) -> BaseResponse[LoginResponse]:
    token = request.cookies.get("refresh_token")
    if not token:
        raise AuthenticationError("Missing refresh token")
    service = AuthService(user_db, session_db)
    result = service.refresh(token)
    response.set_cookie(
        key="refresh_token",
        value=result.tokens.refresh_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=result.tokens.expires_in,
        path="/",
    )
    return BaseResponse(data=result)


@auth_router.post(
    "/logout",
    response_model=BaseResponse[dict[str, str]],
    summary="Logout using refresh token cookie",
    responses=COMMON_ERROR_RESPONSES,
    openapi_extra={"security": []},
)
def logout(
    response: Response,
    request: Request,
    user_db: UserDbDep,
    session_db: SessionDbDep,
) -> BaseResponse[dict[str, str]]:
    token = request.cookies.get("refresh_token")
    if not token:
        raise AuthenticationError("Missing refresh token")
    service = AuthService(user_db, session_db)
    service.logout(token)
    response.delete_cookie(key="refresh_token", path="/")
    return BaseResponse(data={"message": "logged out"})


@auth_router.post(
    "/forgot-password",
    response_model=BaseResponse[ForgotPasswordResponse],
    summary="Request a password reset email",
    responses=COMMON_ERROR_RESPONSES,
)
def forgot_password(payload: ForgotPasswordRequest, user_db: UserDbDep, password_reset_db: PasswordResetDbDep) -> BaseResponse[ForgotPasswordResponse]:
    service = AuthService(user_db, password_reset_db=password_reset_db)
    return BaseResponse(data=service.forgot_password(payload.email))


@auth_router.post(
    "/reset-password",
    response_model=BaseResponse[ResetPasswordResponse],
    summary="Reset password using a valid reset token",
    responses=COMMON_ERROR_RESPONSES,
)
def reset_password(payload: ResetPasswordRequest, user_db: UserDbDep, password_reset_db: PasswordResetDbDep, session_db: SessionDbDep) -> BaseResponse[ResetPasswordResponse]:
    service = AuthService(user_db, session_db=session_db, password_reset_db=password_reset_db)
    return BaseResponse(data=service.reset_password(payload.token, payload.new_password.get_secret_value()))


@auth_router.get(
    "/me",
    response_model=BaseResponse[UserPublic],
    summary="Get current user from Bearer token in Swagger Authorize",
    responses=COMMON_ERROR_RESPONSES,
)
def me(current_user: CurrentUserDep) -> BaseResponse[UserPublic]:
    return BaseResponse(data=UserPublic(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        tenant_id=current_user.tenant_id,
        status=current_user.status,
        role_id=current_user.role_id,
        role_code=current_user.role.code if current_user.role else None,
    ))


@auth_router.get(
    "/me/permission-check",
    response_model=BaseResponse[dict[str, str]],
    summary="Demo endpoint for permission guard",
    responses={
        200: {"description": "Permission granted"},
        401: COMMON_ERROR_RESPONSES[401],
        403: COMMON_ERROR_RESPONSES[403],
    },
)
def me_permission_check(current_user: User = Depends(permission_guard("user", "read"))) -> BaseResponse[dict[str, str]]:
    return BaseResponse(data={"message": f"permission granted for {current_user.email}"})


@auth_router.get(
    "/me/owner-check",
    response_model=BaseResponse[dict[str, str]],
    summary="Demo endpoint for ownership check",
    responses={
        200: {"description": "Ownership granted"},
        401: COMMON_ERROR_RESPONSES[401],
        403: COMMON_ERROR_RESPONSES[403],
    },
)
def me_owner_check(current_user: CurrentUserDep, owner_user_id: int) -> BaseResponse[dict[str, str]]:
    from app.security.rbac import can_access_own_resource

    if not can_access_own_resource(current_user=current_user, owner_user_id=owner_user_id):
        raise PermissionDeniedError("Not enough permissions")
    return BaseResponse(data={"message": f"ownership granted for {current_user.email}"})


@auth_router.post(
    "/me/change-password",
    response_model=BaseResponse[ChangePasswordResponse],
    summary="Change password for the currently authenticated user",
    description=(
        "Đổi mật khẩu tài khoản hiện tại. Yêu cầu xác thực mật khẩu cũ (`current_password`) "
        "trước khi đặt mật khẩu mới (`new_password`). Sau khi đổi thành công, "
        "**tất cả các phiên đăng nhập khác sẽ bị thu hồi** (forced re-login trên thiết bị khác)."
    ),
    responses={
        200: {"description": "Password changed successfully"},
        401: COMMON_ERROR_RESPONSES[401],
    },
)
def change_password(
    payload: ChangePasswordRequest,
    current_user: CurrentUserDep,
    user_db: UserDbDep,
    session_db: SessionDbDep,
) -> BaseResponse[ChangePasswordResponse]:
    service = AuthService(user_db, session_db=session_db)
    result = service.change_password(
        current_user,
        payload.current_password.get_secret_value(),
        payload.new_password.get_secret_value(),
    )
    return BaseResponse(data=result)
