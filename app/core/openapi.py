"""Custom OpenAPI generation for consistent error docs and auth schemes."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from app.api.docs.common import ERROR_RESPONSE_SCHEMA
from app.api.docs.security import AUTH_SCHEMES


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
