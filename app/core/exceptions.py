"""Custom application exceptions."""
from fastapi import HTTPException
from starlette import status


class AppError(Exception):
    """Base application error."""


class HealthCheckError(AppError):
    """Raised when health check fails."""


class NotFoundError(HTTPException):
    """Raised when a requested resource is not found."""

    def __init__(self, detail: str = "Resource not found"):
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
