"""Security package for auth, RBAC, and shared exceptions."""
from app.security.auth import (
    decode_access_token,
    decode_refresh_token,
    get_token_expiry_seconds,
)
from app.security.exceptions import AuthenticationError, PermissionDeniedError
from app.security.guards import can_access_own_resource
from app.security.passwords import hash_password, hash_value, normalize_email, verify_password
from app.security.rbac import (
    AccessContext,
    AccessDecision,
    MVP_ROLE_PERMISSION_MAP,
    can_access,
    evaluate_rbac,
    permission_code,
    require_permission,
)
from app.security.tokens import (
    TOKEN_TYPE_BEARER,
    TokenPair,
    create_access_token,
    create_refresh_token,
    create_token,
    create_token_pair,
)

__all__ = [
    "TOKEN_TYPE_BEARER",
    "TokenPair",
    "create_access_token",
    "create_refresh_token",
    "create_token",
    "create_token_pair",
    "decode_access_token",
    "decode_refresh_token",
    "get_token_expiry_seconds",
    "hash_password",
    "hash_value",
    "normalize_email",
    "verify_password",
    "AuthenticationError",
    "PermissionDeniedError",
    "AccessContext",
    "AccessDecision",
    "MVP_ROLE_PERMISSION_MAP",
    "can_access",
    "can_access_own_resource",
    "evaluate_rbac",
    "permission_code",
    "require_permission",
]
