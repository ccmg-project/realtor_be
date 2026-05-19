"""Search/retrieval service for Epic 5."""
from __future__ import annotations

from fastapi import Depends

from app.models.user import User
from app.repositories.listing_repository import ListingDatabaseService, build_listing_db
from app.repositories.search_repository import SearchDatabaseService, build_search_db
from app.schemas.search import (
    SearchFeedbackRequest,
    SearchFeedbackResult,
    SearchFilters,
    SearchRequest,
    SearchResult,
    SearchResultItem,
)
from app.security.exceptions import ListingForbiddenError


class SearchService:
    """Service layer for search/retrieval flow."""

    def __init__(self, listing_db: ListingDatabaseService, search_db: SearchDatabaseService | None = None):
        self.listing_db = listing_db
        self.search_db = search_db

    def search_listings(self, current_user: User, payload: SearchRequest | SearchFilters) -> SearchResult:
        self._ensure_tenant_scope(current_user)

        query_text, filters = self._normalize_payload(payload)
        location_json = filters.get("location_json") or {}
        items, total = self.listing_db.list_by_tenant(
            tenant_id=current_user.tenant_id,
            status=filters.get("status"),
            min_price=filters.get("min_price"),
            max_price=filters.get("max_price"),
            min_area=filters.get("min_area"),
            max_area=filters.get("max_area"),
            property_type=filters.get("property_type"),
            listing_type=filters.get("listing_type"),
            location_json=location_json,
            tag=filters.get("tag"),
            min_front=filters.get("min_front"),
            max_front=filters.get("max_front"),
            min_room=filters.get("min_room"),
            max_room=filters.get("max_room"),
            min_toilet=filters.get("min_toilet"),
            max_toilet=filters.get("max_toilet"),
            min_floor=filters.get("min_floor"),
            max_floor=filters.get("max_floor"),
            limit=filters["limit"],
            offset=filters["offset"],
            sort_by=filters["sort_by"],
            sort_order=filters["sort_order"],
        )

        search_query_id = None
        if self.search_db is not None and isinstance(payload, SearchRequest):
            search_query_id = self._write_query_log(current_user, payload, filters)

        return SearchResult(
            items=[SearchResultItem.model_validate(item) for item in items],
            total=total,
            limit=filters["limit"],
            offset=filters["offset"],
            query_text=query_text,
            search_query_id=search_query_id,
            applied_filters=filters,
        )

    def log_feedback(self, current_user: User, payload: SearchFeedbackRequest) -> SearchFeedbackResult:
        self._ensure_tenant_scope(current_user)
        if self.search_db is None:
            return SearchFeedbackResult(saved=0)
        try:
            self.search_db.save_feedback(
                tenant_id=current_user.tenant_id,
                search_query_id=payload.search_query_id,
                listing_id=payload.listing_id,
                feedback_type=payload.feedback_type,
            )
            return SearchFeedbackResult(saved=1)
        except Exception:  # noqa: BLE001
            # Search feedback logging is best-effort in MVP.
            return SearchFeedbackResult(saved=0)

    def _write_query_log(self, current_user: User, payload: SearchRequest, filters: dict[str, object]) -> int | None:
        try:
            query = self.search_db.save_query(  # type: ignore[union-attr]
                tenant_id=current_user.tenant_id,
                broker_user_id=current_user.id,
                query_text=payload.query_text,
                parsed_filters=filters,
                intent=payload.intent,
                client_id=payload.client_id,
                session_id=payload.session_id,
            )
            return query.id
        except Exception:  # noqa: BLE001
            # Search query logging is best-effort in MVP.
            return None

    def _normalize_payload(self, payload: SearchRequest | SearchFilters) -> tuple[str, dict[str, object]]:
        if isinstance(payload, SearchRequest):
            filters = payload.model_dump(exclude={"query_text", "client_id", "session_id", "intent"})
            query_text = payload.query_text
        else:
            filters = payload.model_dump()
            query_text = ""

        location_parts = {key: filters.pop(key) for key in ("province", "district", "ward", "street", "number") if key in filters and filters.get(key) is not None}
        if location_parts:
            filters["location_json"] = location_parts

        return query_text, filters

    def _ensure_tenant_scope(self, user: User) -> None:
        if user.tenant_id is None:
            raise ListingForbiddenError("Tenant scope required")


def get_search_service(
    listing_db: ListingDatabaseService = Depends(build_listing_db),
    search_db: SearchDatabaseService = Depends(build_search_db),
) -> SearchService:
    return SearchService(listing_db, search_db)
