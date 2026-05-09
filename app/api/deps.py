"""Shared FastAPI dependencies."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import AuthenticationError
from app.repositories.database_service import AuthDatabaseService, build_auth_database_service
from app.repositories.models import User
from app.services.auth import AuthService


SettingsDep = Annotated[Settings, Depends(get_settings)]
DbSessionDep = Annotated[Session, Depends(get_db)]
AuthDbDep = Annotated[AuthDatabaseService, Depends(build_auth_database_service)]
AccessTokenDep = Annotated[str | None, Header(alias="Authorization")]
RefreshTokenDep = Annotated[str | None, Header(alias="X-Refresh-Token")]


async def get_current_user(access_token: AccessTokenDep, auth_db: AuthDbDep) -> User:
    if not access_token:
        raise AuthenticationError("Missing authorization header")

    scheme, _, token = access_token.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise AuthenticationError("Missing authorization header")

    service = AuthService(auth_db)
    return service.current_user_from_access_token(token)


CurrentUserDep = Annotated[User, Depends(get_current_user)]
