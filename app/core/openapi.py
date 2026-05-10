"""Custom OpenAPI generation for consistent error docs and auth schemes.

All OpenAPI customization is consolidated here:
- Error response schema for Swagger UI
- Security schemes (BearerAuth, RefreshTokenAuth)
- Custom openapi() override for FastAPI
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

# ---------------------------------------------------------------------------
# OpenAPI error schema (used by routers via COMMON_ERROR_RESPONSES)
# ---------------------------------------------------------------------------

ERROR_RESPONSE_SCHEMA = {
    "title": "ErrorResponse",
    "type": "object",
    "properties": {
        "success": {"type": "boolean", "example": False},
        "status_code": {"type": "integer", "example": 400},
        "message": {"type": "string", "example": "Bad request"},
        "details": {"nullable": True},
    },
    "required": ["success", "status_code", "message"],
}

COMMON_ERROR_RESPONSES = {
    401: {
        "description": "Unauthorized - missing or invalid token",
        "content": {
            "application/json": {
                "schema": {"$ref": "#/components/schemas/ErrorResponse"}
            }
        },
    },
    403: {
        "description": "Forbidden - insufficient permissions",
        "content": {
            "application/json": {
                "schema": {"$ref": "#/components/schemas/ErrorResponse"}
            }
        },
    },
}

# ---------------------------------------------------------------------------
# OpenAPI security schemes
# ---------------------------------------------------------------------------

AUTH_SCHEMES = {
    "BearerAuth": {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
        "description": "Paste the access token from /auth/login here.",
    },
    "RefreshTokenAuth": {
        "type": "apiKey",
        "in": "header",
        "name": "X-Refresh-Token",
        "description": "Paste the refresh token from /auth/login here for refresh/logout endpoints.",
    },
}

# ---------------------------------------------------------------------------
# FastAPI openapi() override
# ---------------------------------------------------------------------------


def custom_openapi(app: FastAPI):
    def _custom_openapi():
        if app.openapi_schema:
            return app.openapi_schema

        openapi_schema = get_openapi(
            title=app.title,
            version=app.version,
            routes=app.routes,
            description=app.description,
        )
        components = openapi_schema.setdefault("components", {})
        schemas = components.setdefault("schemas", {})
        security_schemes = components.setdefault("securitySchemes", {})
        schemas.setdefault("ErrorResponse", ERROR_RESPONSE_SCHEMA)
        security_schemes.update(AUTH_SCHEMES)

        app.openapi_schema = openapi_schema
        return app.openapi_schema

    return _custom_openapi
