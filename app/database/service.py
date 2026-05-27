"""Shared persistence helper service."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Generic, TypeVar

from sqlalchemy import func, select
from sqlalchemy.orm import Session

T = TypeVar("T")


@dataclass(frozen=True)
class PageResult(Generic[T]):
    items: list[T]
    total: int


class DatabaseService:
    """Centralized persistence helper for repository classes."""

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

    def update(self, obj: Any, update_data: dict) -> Any:
        for key, value in update_data.items():
            setattr(obj, key, value)
        self.flush()
        self.refresh(obj)
        return obj

    def soft_delete(self, obj: Any) -> Any:
        if hasattr(obj, "deleted_at"):
            setattr(obj, "deleted_at", self.now())
        self.flush()
        self.refresh(obj)
        return obj

    def now(self) -> datetime:
        return datetime.now(timezone.utc)
