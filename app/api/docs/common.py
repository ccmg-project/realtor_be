"""Shared API response schemas and helpers."""
from __future__ import annotations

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
