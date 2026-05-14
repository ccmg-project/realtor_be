"""Listing domain DAO — listings, import_jobs."""
from __future__ import annotations

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.service import DatabaseService
from app.database.session import get_db
from app.models.listing import ImportJob, Listing
from app.security.tenant import scope_to_tenant


class ListingDatabaseService(DatabaseService):
    """Database operations for listings and import jobs."""

    def find_by_id(self, listing_id: int, tenant_id: int | None = None) -> Listing | None:
        stmt = select(Listing).where(Listing.id == listing_id)
        if tenant_id is not None:
            stmt = scope_to_tenant(stmt, Listing, tenant_id)
        return self.session.scalars(stmt.limit(1)).first()

    def find_active_by_id(self, listing_id: int, tenant_id: int) -> Listing | None:
        stmt = select(Listing).where(Listing.id == listing_id, Listing.deleted_at.is_(None))
        stmt = scope_to_tenant(stmt, Listing, tenant_id)
        return self.session.scalars(stmt.limit(1)).first()

    def list_by_tenant(
        self,
        tenant_id: int,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Listing]:
        stmt = select(Listing).where(Listing.deleted_at.is_(None))
        stmt = scope_to_tenant(stmt, Listing, tenant_id)
        if status:
            stmt = stmt.where(Listing.status == status)
        stmt = stmt.offset(offset).limit(limit)
        return list(self.session.scalars(stmt).all())

    def soft_delete(self, listing: Listing) -> Listing:
        from datetime import datetime, timezone
        listing.deleted_at = datetime.now(timezone.utc)
        self.flush()
        return listing

    # --- Import jobs ---

    def find_import_job(self, job_id: int) -> ImportJob | None:
        return self.session.get(ImportJob, job_id)

    def list_import_jobs(self, tenant_id: int, limit: int = 20, offset: int = 0) -> list[ImportJob]:
        stmt = select(ImportJob).order_by(ImportJob.created_at.desc()).offset(offset).limit(limit)
        stmt = scope_to_tenant(stmt, ImportJob, tenant_id)
        return list(self.session.scalars(stmt).all())


def build_listing_db(session: Session = Depends(get_db)) -> ListingDatabaseService:
    return ListingDatabaseService(session)
