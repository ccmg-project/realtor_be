"""Authentication-related FastAPI dependencies."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header

from app.security.exceptions import AuthenticationError
from app.models.user import User
from app.repositories.password_reset_repository import PasswordResetDatabaseService, build_password_reset_db
from app.repositories.session_repository import SessionDatabaseService, build_session_db
from app.repositories.user_repository import UserDatabaseService, build_user_db
from app.services.auth import AuthService

UserDbDep = Annotated[UserDatabaseService, Depends(build_user_db)]
SessionDbDep = Annotated[SessionDatabaseService, Depends(build_session_db)]
PasswordResetDbDep = Annotated[PasswordResetDatabaseService, Depends(build_password_reset_db)]
AccessTokenDep = Annotated[str | None, Header(alias="Authorization")]
RefreshTokenDep = Annotated[str | None, Header(alias="X-Refresh-Token")]


async def get_current_user(access_token: AccessTokenDep, user_db: UserDbDep) -> User:
    if not access_token:
        raise AuthenticationError("Missing authorization header")

    scheme, _, token = access_token.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise AuthenticationError("Missing authorization header")

    service = AuthService(user_db)
    return service.current_user_from_access_token(token)


CurrentUserDep = Annotated[User, Depends(get_current_user)]
