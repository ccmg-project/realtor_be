"""Custom OpenAPI generation for consistent error docs and auth schemes.

All OpenAPI customization is consolidated here:
- Error response schema for Swagger UI
- Security schemes (HTTPBearer, RefreshTokenAuth)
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
    "HTTPBearer": {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
        "description": "Paste the access token from /auth/login here.",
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

        # Ensure ListingCreate schema is registered
        if "ListingCreate" not in schemas:
            from app.schemas.listing import ListingCreate
            schemas["ListingCreate"] = ListingCreate.model_json_schema()

        # Custom Swagger forms for Listing creation and upload image endpoints
        paths = openapi_schema.get("paths", {})

        # 1. POST /api/v1/listings -> show both JSON and multipart/form-data forms
        post_listings_path = paths.get("/api/v1/listings", {})
        if "post" in post_listings_path:
            post_listings_path["post"]["requestBody"] = {
                "required": True,
                "content": {
                    "application/json": {
                        "schema": {
                            "$ref": "#/components/schemas/ListingCreate"
                        }
                    },
                    "multipart/form-data": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                # ── required text fields ──────────────────────
                                "title": {
                                    "type": "string",
                                    "maxLength": 255,
                                    "description": "Tiêu đề listing",
                                    "example": "Căn hộ 2PN Quận 7"
                                },
                                "listing_type": {
                                    "type": "string",
                                    "enum": ["sale", "rent"],
                                    "description": "Loại listing: sale hoặc rent",
                                    "example": "sale"
                                },
                                "property_type": {
                                    "type": "string",
                                    "description": "Loại bất động sản",
                                    "example": "apartment"
                                },
                                # ── optional scalar fields ────────────────────
                                "description": {
                                    "type": "string",
                                    "description": "Mô tả chi tiết",
                                    "example": "Căn hộ đẹp, view sông, nội thất đầy đủ"
                                },
                                "price": {
                                    "type": "number",
                                    "minimum": 0,
                                    "description": "Giá (VNĐ)",
                                    "example": 3500000000
                                },
                                "area": {
                                    "type": "number",
                                    "minimum": 0,
                                    "description": "Diện tích (m²)",
                                    "example": 72
                                },
                                "status": {
                                    "type": "string",
                                    "enum": ["active", "draft", "inactive"],
                                    "description": "Trạng thái listing",
                                    "example": "draft"
                                },
                                "address_text": {
                                    "type": "string",
                                    "description": "Địa chỉ dạng text",
                                    "example": "123 Nguyễn Văn Linh, Quận 7, TP.HCM"
                                },
                                # ── complex fields (JSON string) ──────────────
                                "location_json": {
                                    "type": "string",
                                    "description": "JSON object vị trí. Ví dụ: {\"city\": \"Ho Chi Minh\", \"district\": \"7\"}",
                                    "example": "{\"city\": \"Ho Chi Minh\", \"district\": \"7\"}"
                                },
                                "geo": {
                                    "type": "string",
                                    "description": "JSON object toạ độ. Ví dụ: {\"lat\": 10.73, \"lng\": 106.72}",
                                    "example": "{\"lat\": 10.73, \"lng\": 106.72}"
                                },
                                "tags": {
                                    "type": "string",
                                    "description": "JSON array tags. Ví dụ: [\"mới\", \"hot\"]",
                                    "example": "[\"mới\", \"hot\"]"
                                },
                                "attributes": {
                                    "type": "string",
                                    "description": "JSON object thuộc tính. Ví dụ: {\"bedrooms\": 2, \"bathrooms\": 1}",
                                    "example": "{\"bedrooms\": 2, \"bathrooms\": 1}"
                                },
                                # ── file upload ───────────────────────────────
                                "files": {
                                    "type": "array",
                                    "items": {
                                        "type": "string",
                                        "format": "binary"
                                    },
                                    "description": "Ảnh cần tải lên (có thể chọn nhiều file)"
                                }
                            },
                            "required": ["title", "listing_type", "property_type"]
                        }
                    }
                }
            }

        # 2. PUT /api/v1/listings/{listing_id}/uploadimage -> show binary file upload form
        put_upload_path = paths.get("/api/v1/listings/{listing_id}/uploadimage", {})
        if "put" in put_upload_path:
            put_upload_path["put"]["requestBody"] = {
                "required": True,
                "content": {
                    "multipart/form-data": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                "files": {
                                    "type": "array",
                                    "items": {
                                        "type": "string",
                                        "format": "binary"
                                    },
                                    "description": "Image files to upload"
                                }
                            },
                            "required": ["files"]
                        }
                    }
                }
            }

        app.openapi_schema = openapi_schema
        return app.openapi_schema

    return _custom_openapi
