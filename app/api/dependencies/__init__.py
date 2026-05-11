"""FastAPI dependency package."""
from app.api.dependencies.auth import AccessTokenDep, CurrentUserDep, RefreshTokenDep, SessionDbDep, UserDbDep
from app.api.dependencies.permissions import PermissionDbDep
from app.api.dependencies.tenant import TenantIdDep

__all__ = [
    "AccessTokenDep",
    "CurrentUserDep",
    "RefreshTokenDep",
    "SessionDbDep",
    "UserDbDep",
    "PermissionDbDep",
    "TenantIdDep",
]
