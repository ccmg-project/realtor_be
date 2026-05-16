"""Search API placeholders with RBAC guards."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies.rbac import permission_guard
from app.api.dependencies.tenant import get_tenant_context
from app.core.responses import BaseResponse

search_router = APIRouter(prefix="/search", tags=["search"], dependencies=[Depends(get_tenant_context)])


@search_router.get("", response_model=BaseResponse[dict[str, str]], summary="Search listings")
def search_listings(current_user=Depends(permission_guard("search", "read"))) -> BaseResponse[dict[str, str]]:
    return BaseResponse(data={"message": f"search read granted for {current_user.email}"})


@search_router.post("", response_model=BaseResponse[dict[str, str]], summary="Create search query log")
def create_search_query(current_user=Depends(permission_guard("search", "create"))) -> BaseResponse[dict[str, str]]:
    return BaseResponse(data={"message": f"search create granted for {current_user.email}"})
