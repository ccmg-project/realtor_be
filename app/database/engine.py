"""SQLAlchemy engine configuration."""
from __future__ import annotations

from sqlalchemy import create_engine

from app.core.config import settings

DATABASE_URL = getattr(settings, "database_url", None)

engine = create_engine(DATABASE_URL, echo=False)
