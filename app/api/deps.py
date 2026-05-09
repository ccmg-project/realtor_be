"""Shared FastAPI dependencies."""
from __future__ import annotations

from dataclasses import dataclass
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


@dataclass(frozen=True)
class RequestContext:
    """Minimal request-scoped context placeholder."""

    access_token: str | None = None
    refresh_token: str | None = None


async def get_request_context(
    authorization: Annotated[str | None, Header(default=None)] = None,
    x_refresh_token: Annotated[str | None, Header(default=None)] = None,
) -> RequestContext:
    """Return a minimal request context for auth/tenant wiring."""
    if not authorization:
        return RequestContext(refresh_token=x_refresh_token)

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        return RequestContext(refresh_token=x_refresh_token)

    return RequestContext(access_token=token, refresh_token=x_refresh_token)


RequestContextDep = Annotated[RequestContext, Depends(get_request_context)]


async def get_current_user(request_context: RequestContextDep, auth_db: AuthDbDep) -> User:
    if not request_context.access_token:
        raise AuthenticationError("Missing authorization header")

    service = AuthService(auth_db)
    return service.current_user_from_access_token(request_context.access_token)


CurrentUserDep = Annotated[User, Depends(get_current_user)]
