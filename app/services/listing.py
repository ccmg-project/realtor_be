"""Listing business logic service."""
from __future__ import annotations

from typing import Any

from fastapi import Depends, HTTPException

from app.models.listing import Listing
from app.models.user import User
from app.repositories.listing_repository import ListingDatabaseService, build_listing_db
from app.schemas.listing import ListingCreate, ListingUpdate


class ListingService:
    """Service layer for Listing domain logic."""

    def __init__(self, db: ListingDatabaseService):
        self.db = db

    def create_listing(self, current_user: User, data: ListingCreate) -> Listing:
        create_data = data.model_dump()
        create_data["tenant_id"] = current_user.tenant_id
        create_data["created_by"] = current_user.id
        create_data["updated_by"] = current_user.id
        create_data["owner_user_id"] = current_user.id
        
        listing = self.db.create(create_data)
        self.db.commit()
        self.db.refresh(listing)
        return listing

    def get_listing(self, current_user: User, listing_id: int) -> Listing:
        listing = self.db.find_active_by_id(listing_id, current_user.tenant_id)
        if not listing:
            raise HTTPException(status_code=404, detail="Listing not found")
        return listing

    def list_listings(
        self,
        current_user: User,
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
    ) -> list[Listing]:
        return self.db.list_by_tenant(
            tenant_id=current_user.tenant_id,
            status=status,
            keyword=keyword,
            min_price=min_price,
            max_price=max_price,
            min_area=min_area,
            max_area=max_area,
            property_type=property_type,
            listing_type=listing_type,
            limit=limit,
            offset=offset,
        )

    def update_listing(self, current_user: User, listing_id: int, data: ListingUpdate) -> Listing:
        listing = self.get_listing(current_user, listing_id)
        self._enforce_ownership(current_user, listing)
        
        update_data = data.model_dump(exclude_unset=True)
        if not update_data:
            return listing
            
        update_data["updated_by"] = current_user.id
        updated_listing = self.db.update(listing, update_data)
        self.db.commit()
        self.db.refresh(updated_listing)
        return updated_listing

    def delete_listing(self, current_user: User, listing_id: int) -> Listing:
        listing = self.get_listing(current_user, listing_id)
        self._enforce_ownership(current_user, listing)
        deleted_listing = self.db.soft_delete(listing)
        self.db.commit()
        return deleted_listing
        
    def _enforce_ownership(self, user: User, listing: Listing) -> None:
        """Check if user has permission to modify the listing."""
        # Tenant Admin and Super Admin can bypass ownership check
        if user.role and user.role.code in ("TENANT_ADMIN", "SUPER_ADMIN"):
            return
            
        if listing.owner_user_id != user.id:
            raise HTTPException(
                status_code=403, 
                detail="Forbidden: You do not have permission to modify this listing"
            )


def get_listing_service(db: ListingDatabaseService = Depends(build_listing_db)) -> ListingService:
    return ListingService(db)
