"""Central database module for SQLAlchemy 2.0.

This module is intentionally the single place that knows how to create the
engine, sessions, and common query helpers so the rest of the application can
stay database-agnostic.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Generic, Iterator, TypeVar

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


DATABASE_URL = getattr(settings, "database_url", None)


engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """Base class for all ORM models."""


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_session() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


T = TypeVar("T")


@dataclass(frozen=True)
class PageResult(Generic[T]):
    items: list[T]
    total: int


class DatabaseService:
    """Centralized persistence helper.

    Keep query primitives here to reduce ORM coupling in services. This is the
    rough equivalent of a shared database service layer in a Nest codebase.
    """

    def __init__(self, session: Session):
        self.session = session

    def add(self, obj: Any):
        self.session.add(obj)
        return obj

    def add_all(self, objs: list[Any]):
        self.session.add_all(objs)
        return objs

    def delete(self, obj: Any):
        self.session.delete(obj)
        return obj

    def flush(self):
        self.session.flush()

    def refresh(self, obj: Any):
        self.session.refresh(obj)
        return obj

    def commit(self):
        self.session.commit()

    def rollback(self):
        self.session.rollback()

    def scalar(self, stmt):
        return self.session.scalar(stmt)

    def scalars(self, stmt):
        return self.session.scalars(stmt)

    def execute(self, stmt):
        return self.session.execute(stmt)

    def find_first(self, model: Any, *criteria: Any):
        stmt = select(model).where(*criteria).limit(1)
        return self.session.scalars(stmt).first()

    def find_many(self, model: Any, *criteria: Any, limit: int | None = None, offset: int | None = None):
        stmt = select(model).where(*criteria)
        if offset is not None:
            stmt = stmt.offset(offset)
        if limit is not None:
            stmt = stmt.limit(limit)
        return list(self.session.scalars(stmt).all())

    def count(self, model, *criteria) -> int:
        stmt = select(func.count()).select_from(model).where(*criteria)
        return int(self.session.scalar(stmt) or 0)

    def get_or_none(self, model, object_id):
        return self.session.get(model, object_id)

    def create(self, obj):
        self.add(obj)
        self.flush()
        self.refresh(obj)
        return obj

    def now(self) -> datetime:
        return datetime.now(timezone.utc)


__all__ = ["Base", "DatabaseService", "SessionLocal", "engine", "get_session"]
