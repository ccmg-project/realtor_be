"""Listing API placeholders with RBAC guards."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies.rbac import permission_guard
from app.api.dependencies.tenant import TenantContextDep

listing_router = APIRouter(prefix="/listings", tags=["listings"], dependencies=[Depends(TenantContextDep)])


@listing_router.get("", summary="List listings")
def list_listings(current_user=Depends(permission_guard("listing", "read"))) -> dict[str, str]:
    return {"message": f"listing read granted for {current_user.email}"}


@listing_router.post("", summary="Create listing")
def create_listing(current_user=Depends(permission_guard("listing", "create"))) -> dict[str, str]:
    return {"message": f"listing create granted for {current_user.email}"}


@listing_router.patch("/{listing_id}", summary="Update listing")
def update_listing(listing_id: int, current_user=Depends(permission_guard("listing", "update"))) -> dict[str, str]:
    return {"message": f"listing {listing_id} update granted for {current_user.email}"}


@listing_router.delete("/{listing_id}", summary="Delete listing")
def delete_listing(listing_id: int, current_user=Depends(permission_guard("listing", "delete"))) -> dict[str, str]:
    return {"message": f"listing {listing_id} delete granted for {current_user.email}"}
