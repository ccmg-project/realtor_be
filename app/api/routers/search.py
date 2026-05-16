"""Search API placeholders with RBAC guards."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies.rbac import permission_guard
from app.api.dependencies.tenant import get_tenant_context

search_router = APIRouter(prefix="/search", tags=["search"], dependencies=[Depends(get_tenant_context)])


@search_router.get("", summary="Search listings")
def search_listings(current_user=Depends(permission_guard("search", "read"))) -> dict[str, str]:
    return {"message": f"search read granted for {current_user.email}"}


@search_router.post("", summary="Create search query log")
def create_search_query(current_user=Depends(permission_guard("search", "create"))) -> dict[str, str]:
    return {"message": f"search create granted for {current_user.email}"}
