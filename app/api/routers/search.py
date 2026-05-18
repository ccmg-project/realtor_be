"""Search API routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies.rbac import permission_guard
from app.api.dependencies.tenant import get_tenant_context
from app.core.responses import BaseResponse
from app.models.user import User
from app.schemas.search import SearchRequest, SearchResult
from app.services.search import SearchService, get_search_service

search_router = APIRouter(prefix="/search", tags=["search"], dependencies=[Depends(get_tenant_context)])


@search_router.post("", response_model=BaseResponse[SearchResult], summary="Search listings with payload")
def search_listings_payload(
    payload: SearchRequest,
    current_user: User = Depends(permission_guard("search", "read")),
    service: SearchService = Depends(get_search_service),
) -> BaseResponse[SearchResult]:
    return BaseResponse(data=service.search_listings(current_user=current_user, payload=payload))


@search_router.post("/feedback", response_model=BaseResponse[dict[str, int]], summary="Create search feedback")
def create_search_feedback(
    search_query_id: int,
    listing_id: int | None = None,
    feedback_type: str = "click",
    current_user: User = Depends(permission_guard("search", "create")),
    service: SearchService = Depends(get_search_service),
) -> BaseResponse[dict[str, int]]:
    if service.search_db is None:
        return BaseResponse(data={"saved": 0})
    service.search_db.save_feedback(  # type: ignore[union-attr]
        tenant_id=current_user.tenant_id,
        search_query_id=search_query_id,
        listing_id=listing_id,
        feedback_type=feedback_type,
    )
    return BaseResponse(data={"saved": 1})
