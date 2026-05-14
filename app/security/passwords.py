"""Password and value hashing helpers."""
from __future__ import annotations

import hashlib

from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=[settings.password_hash_scheme], deprecated="auto")


def normalize_email(email: str) -> str:
    return email.strip().lower()


def hash_value(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return pwd_context.verify(plain_password, password_hash)
