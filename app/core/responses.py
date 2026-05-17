"""Consistent API responses and exception handlers."""
from __future__ import annotations

from typing import Any, Generic, TypeVar

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logger import logger

T = TypeVar("T")

class BaseResponse(BaseModel, Generic[T]):
    success: bool = Field(default=True)
    status_code: int = Field(default=200)
    message: str = Field(default="Success")
    data: T | None = None


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, tuple):
        return [_json_safe(item) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def api_error_response(status_code: int, message: str, *, details: Any | None = None) -> JSONResponse:
    payload: dict[str, Any] = {
        "success": False,
        "status_code": status_code,
        "message": message,
    }
    if details is not None:
        payload["details"] = _json_safe(details)
    return JSONResponse(status_code=status_code, content=payload)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        logger.warning("HTTP %s: %s", exc.status_code, exc.detail)
        return api_error_response(exc.status_code, str(exc.detail))

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        logger.warning("Validation error: %s", exc.errors())
        return api_error_response(422, "Validation error", details=exc.errors())

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unexpected error", exc_info=exc)
        return api_error_response(500, "Internal server error")
