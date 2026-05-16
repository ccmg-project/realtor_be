"""Listing API routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies.rbac import permission_guard
from app.api.dependencies.tenant import get_tenant_context
from app.models.user import User
from app.schemas.listing import ListingCreate, ListingListFilters, ListingListResponse, ListingResponse, ListingStatusUpdate, ListingUpdate
from app.services.listing import ListingService, get_listing_service

listing_router = APIRouter(prefix="/listings", tags=["listings"], dependencies=[Depends(get_tenant_context)])


@listing_router.get("", response_model=ListingListResponse, summary="List listings")
def list_listings(
    current_user: User = Depends(permission_guard("listing", "read")),
    service: ListingService = Depends(get_listing_service),
    filters: ListingListFilters = Depends(),
) -> ListingListResponse:
    items, total = service.list_listings(current_user=current_user, **filters.model_dump())
    return ListingListResponse(items=items, total=total, **filters.model_dump())


@listing_router.post("", response_model=ListingResponse, summary="Create listing")
def create_listing(
    payload: ListingCreate,
    current_user: User = Depends(permission_guard("listing", "create")),
    service: ListingService = Depends(get_listing_service),
) -> ListingResponse:
    return service.create_listing(current_user, payload)


@listing_router.get("/{listing_id}", response_model=ListingResponse, summary="Get listing detail")
def get_listing(
    listing_id: int,
    current_user: User = Depends(permission_guard("listing", "read")),
    service: ListingService = Depends(get_listing_service),
) -> ListingResponse:
    return service.get_listing(current_user, listing_id)


@listing_router.patch("/{listing_id}", response_model=ListingResponse, summary="Update listing")
def update_listing(
    listing_id: int,
    payload: ListingUpdate,
    current_user: User = Depends(permission_guard("listing", "update")),
    service: ListingService = Depends(get_listing_service),
) -> ListingResponse:
    return service.update_listing(current_user, listing_id, payload)


@listing_router.patch("/{listing_id}/status", response_model=ListingResponse, summary="Update listing status")
def update_listing_status(
    listing_id: int,
    payload: ListingStatusUpdate,
    current_user: User = Depends(permission_guard("listing", "update")),
    service: ListingService = Depends(get_listing_service),
) -> ListingResponse:
    return service.update_listing_status(current_user, listing_id, payload)


@listing_router.delete("/{listing_id}", response_model=ListingResponse, summary="Soft delete listing")
def delete_listing(
    listing_id: int,
    current_user: User = Depends(permission_guard("listing", "delete")),
    service: ListingService = Depends(get_listing_service),
) -> ListingResponse:
    return service.delete_listing(current_user, listing_id)
