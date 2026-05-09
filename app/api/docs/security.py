"""Shared OpenAPI security schemes."""
from __future__ import annotations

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
