"""Declarative base for ORM models."""
from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase

from app.database.service import DatabaseService
from app.database.session import get_db


class Base(DeclarativeBase):
    """Base class for all ORM models."""


__all__ = ["Base", "DatabaseService", "get_db"]
