"""Shared FastAPI dependencies."""
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends

from app.core.config import Settings, get_settings


SettingsDep = Annotated[Settings, Depends(get_settings)]


@dataclass(frozen=True)
class RequestContext:
    """Minimal request-scoped context placeholder."""

    tenant_id: str | None = None
    user_id: str | None = None


async def get_request_context() -> RequestContext:
    """Return a minimal request context for future auth/tenant wiring."""
    return RequestContext()


RequestContextDep = Annotated[RequestContext, Depends(get_request_context)]
