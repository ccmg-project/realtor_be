"""Security utilities for auth and token handling."""
from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException
from jwt import PyJWTError
from passlib.context import CryptContext
from starlette import status

from app.core.config import settings


TOKEN_TYPE_BEARER = "bearer"
pwd_context = CryptContext(schemes=[settings.password_hash_scheme], deprecated="auto")


class AuthenticationError(HTTPException):
    def __init__(self, detail: str = "Invalid authentication credentials"):
        super().__init__(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail)


class PermissionDeniedError(HTTPException):
    def __init__(self, detail: str = "Not enough permissions"):
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


@dataclass(frozen=True)
class TokenPair:
    access_token: str
    refresh_token: str
    expires_at: datetime


def normalize_email(email: str) -> str:
    return email.strip().lower()


def hash_value(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return pwd_context.verify(plain_password, password_hash)


def decode_access_token(token: str) -> dict[str, str]:
    return decode_token(token, expected_type="access")


def decode_refresh_token(token: str) -> dict[str, str]:
    return decode_token(token, expected_type="refresh")


def create_token(prefix: str = "tk") -> str:
    return f"{prefix}_{secrets.token_urlsafe(32)}"


def create_access_token(payload: dict[str, str], expires_minutes: int | None = None) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=expires_minutes or settings.access_token_expire_minutes,
    )
    claims = {**payload, "exp": expire, "type": "access"}
    return jwt.encode(claims, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(payload: dict[str, str], expires_days: int | None = None) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        days=expires_days or settings.refresh_token_expire_days,
    )
    claims = {**payload, "exp": expire, "type": "refresh"}
    return jwt.encode(claims, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str, expected_type: str | None = None) -> dict[str, str]:
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except PyJWTError as exc:
        raise AuthenticationError("Invalid or expired token") from exc

    token_type = payload.get("type")
    if expected_type and token_type != expected_type:
        raise AuthenticationError("Invalid or expired token")
    return payload


def create_token_pair(payload: dict[str, str]) -> TokenPair:
    now = datetime.now(timezone.utc)
    return TokenPair(
        access_token=create_access_token(payload),
        refresh_token=create_refresh_token(payload),
        expires_at=now + timedelta(minutes=settings.access_token_expire_minutes),
    )


def get_token_expiry_seconds() -> int:
    return settings.access_token_expire_minutes * 60
