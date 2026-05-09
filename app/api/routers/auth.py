"""Auth endpoints for Task 2.1."""
from fastapi import APIRouter

from app.api.deps import AuthDbDep, CurrentUserDep
from app.schemas.auth import LoginRequest, LoginResponse, LogoutRequest, RefreshRequest
from app.schemas.user import UserPublic
from app.services.auth import AuthService

auth_router = APIRouter(prefix="/auth", tags=["auth"])


@auth_router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, auth_db: AuthDbDep) -> LoginResponse:
    service = AuthService(auth_db)
    return service.login(payload.email, payload.password)


@auth_router.post("/refresh", response_model=LoginResponse)
def refresh(payload: RefreshRequest, auth_db: AuthDbDep) -> LoginResponse:
    service = AuthService(auth_db)
    return service.refresh(payload.refresh_token)


@auth_router.post("/logout")
def logout(payload: LogoutRequest, auth_db: AuthDbDep) -> dict[str, str]:
    service = AuthService(auth_db)
    service.logout(payload.refresh_token)
    return {"message": "logged out"}


@auth_router.get("/me", response_model=UserPublic)
def me(current_user: CurrentUserDep) -> UserPublic:
    return UserPublic(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        tenant_id=current_user.tenant_id,
        status=current_user.status,
    )
