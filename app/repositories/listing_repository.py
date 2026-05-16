"""Listing domain DAO — listings, import_jobs."""
from __future__ import annotations

from fastapi import Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.service import DatabaseService
from app.database.session import get_db
from app.models.listing import ImportJob, Listing
from app.security.tenant import scope_to_tenant


class ListingDatabaseService(DatabaseService):
    """Database operations for listings and import jobs."""

    def create(self, data: dict) -> Listing:
        listing = Listing(**data)
        self.session.add(listing)
        self.flush()
        return listing

    def bulk_create(self, items: list[dict]) -> list[Listing]:
        listings = [Listing(**item) for item in items]
        self.session.add_all(listings)
        self.flush()
        return listings

    def update(self, listing: Listing, data: dict) -> Listing:
        for key, value in data.items():
            setattr(listing, key, value)
        self.flush()
        return listing

    def find_by_id(self, listing_id: int, tenant_id: int | None = None) -> Listing | None:
        stmt = select(Listing).where(Listing.id == listing_id)
        if tenant_id is not None:
            stmt = scope_to_tenant(stmt, Listing, tenant_id)
        return self.session.scalars(stmt.limit(1)).first()

    def find_active_by_id(self, listing_id: int, tenant_id: int) -> Listing | None:
        stmt = select(Listing).where(Listing.id == listing_id, Listing.deleted_at.is_(None))
        stmt = scope_to_tenant(stmt, Listing, tenant_id)
        return self.session.scalars(stmt.limit(1)).first()

    def find_by_source_ref(self, tenant_id: int, source_type: str, source_ref: str | int | None) -> Listing | None:
        if source_ref is None:
            return None
        stmt = select(Listing).where(Listing.source_type == source_type, Listing.source_ref == str(source_ref))
        stmt = scope_to_tenant(stmt, Listing, tenant_id)
        return self.session.scalars(stmt.limit(1)).first()

    def list_by_tenant(
        self,
        tenant_id: int,
        status: str | None = None,
        keyword: str | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        min_area: float | None = None,
        max_area: float | None = None,
        property_type: str | None = None,
        listing_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Listing], int]:
        stmt = select(Listing).where(Listing.deleted_at.is_(None))
        count_stmt = select(func.count()).select_from(Listing).where(Listing.deleted_at.is_(None))
        stmt = scope_to_tenant(stmt, Listing, tenant_id)
        count_stmt = scope_to_tenant(count_stmt, Listing, tenant_id)

        if status:
            stmt = stmt.where(Listing.status == status)
            count_stmt = count_stmt.where(Listing.status == status)
        if keyword:
            keyword_filter = f"%{keyword}%"
            keyword_clause = (Listing.title.ilike(keyword_filter)) | (Listing.address_text.ilike(keyword_filter))
            stmt = stmt.where(keyword_clause)
            count_stmt = count_stmt.where(keyword_clause)
        if min_price is not None:
            stmt = stmt.where(Listing.price >= min_price)
            count_stmt = count_stmt.where(Listing.price >= min_price)
        if max_price is not None:
            stmt = stmt.where(Listing.price <= max_price)
            count_stmt = count_stmt.where(Listing.price <= max_price)
        if min_area is not None:
            stmt = stmt.where(Listing.area >= min_area)
            count_stmt = count_stmt.where(Listing.area >= min_area)
        if max_area is not None:
            stmt = stmt.where(Listing.area <= max_area)
            count_stmt = count_stmt.where(Listing.area <= max_area)
        if property_type:
            stmt = stmt.where(Listing.property_type == property_type)
            count_stmt = count_stmt.where(Listing.property_type == property_type)
        if listing_type:
            stmt = stmt.where(Listing.listing_type == listing_type)
            count_stmt = count_stmt.where(Listing.listing_type == listing_type)

        total = self.session.scalar(count_stmt) or 0
        items = list(self.session.scalars(stmt.order_by(Listing.created_at.desc()).offset(offset).limit(limit)).all())
        return items, total

    def soft_delete(self, listing: Listing) -> Listing:
        from datetime import datetime, timezone

        listing.deleted_at = datetime.now(timezone.utc)
        self.flush()
        return listing

    def create_import_job(self, data: dict) -> ImportJob:
        job = ImportJob(**data)
        self.session.add(job)
        self.flush()
        return job

    def update_import_job(self, job: ImportJob, data: dict) -> ImportJob:
        for key, value in data.items():
            setattr(job, key, value)
        self.flush()
        return job

    def find_import_job(self, job_id: int) -> ImportJob | None:
        return self.session.get(ImportJob, job_id)

    def list_import_jobs(self, tenant_id: int, limit: int = 20, offset: int = 0) -> list[ImportJob]:
        stmt = select(ImportJob).order_by(ImportJob.created_at.desc()).offset(offset).limit(limit)
        stmt = scope_to_tenant(stmt, ImportJob, tenant_id)
        return list(self.session.scalars(stmt).all())


def build_listing_db(session: Session = Depends(get_db)) -> ListingDatabaseService:
    return ListingDatabaseService(session)
