"""Authentication-related FastAPI dependencies."""
from __future__ import annotations

from typing import Annotated

from fastapi import Cookie, Depends, Header, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.security.exceptions import AuthenticationError
from app.models.user import User
from app.repositories.password_reset_repository import PasswordResetDatabaseService, build_password_reset_db
from app.repositories.session_repository import SessionDatabaseService, build_session_db
from app.repositories.user_repository import UserDatabaseService, build_user_db
from app.services.auth import AuthService

UserDbDep = Annotated[UserDatabaseService, Depends(build_user_db)]
SessionDbDep = Annotated[SessionDatabaseService, Depends(build_session_db)]
PasswordResetDbDep = Annotated[PasswordResetDatabaseService, Depends(build_password_reset_db)]
AccessTokenDep = Annotated[HTTPAuthorizationCredentials | None, Security(HTTPBearer(auto_error=False))]
RefreshTokenDep = Annotated[str | None, Header(alias="X-Refresh-Token")]
RefreshTokenCookieDep = Annotated[str | None, Cookie(alias="refresh_token")]


async def get_current_user(access_token: AccessTokenDep, user_db: UserDbDep) -> User:
    if not access_token or access_token.scheme.lower() != "bearer" or not access_token.credentials:
        raise AuthenticationError("Missing authorization header")

    service = AuthService(user_db)
    return service.current_user_from_access_token(access_token.credentials)


CurrentUserDep = Annotated[User, Depends(get_current_user)]
