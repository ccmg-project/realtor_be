import time
from fastapi import Depends

from app.core.logger import logger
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

        t_total = time.perf_counter()
        query_text, filters = self._normalize_payload(payload)
        logger.info("[SearchService] Performing search for tenant %s (query: '%s', filters: %s)", current_user.tenant_id, query_text, filters)
        
        import concurrent.futures

        lexical_items = []
        lexical_total = 0
        semantic_ids = []

        def run_lexical():
            nonlocal lexical_items, lexical_total
            t_lex = time.perf_counter()
            location_json = filters.get("location_json") or {}
            lexical_items, lexical_total = self.listing_db.list_by_tenant(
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
            logger.info("[SearchService] Lexical SQL search found %d items (total count %d) in %.3fs", len(lexical_items), lexical_total, time.perf_counter() - t_lex)

        def run_semantic():
            nonlocal semantic_ids
            if not query_text.strip():
                return
            t_sem = time.perf_counter()
            try:
                from qdrant_client import QdrantClient
                from qdrant_client.http import models as q_models
                from app.orchestrator.embedding import EmbeddingService
                from app.core.config import get_settings

                settings = get_settings()
                qdrant_url = settings.qdrant_url
                qdrant_api_key = settings.qdrant_api_key
                collection_name = "listings_semantic"

                # 1. Initialize client and generate query vector
                q_client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key)
                embed_service = EmbeddingService.get_instance()
                query_vector = embed_service.encode_single(query_text)

                # 2. Query Qdrant for top matching listing IDs
                results = q_client.query_points(
                    collection_name=collection_name,
                    query=query_vector,
                    query_filter=q_models.Filter(
                        must=[
                            q_models.FieldCondition(
                                key="tenant_id",
                                match=q_models.MatchValue(value=current_user.tenant_id)
                            )
                        ]
                    ),
                    limit=filters.get("limit", 10)
                )

                # 3. Retrieve listing IDs
                semantic_ids = [res.payload["listing_id"] for res in results.points if "listing_id" in res.payload]
                logger.info("[SearchService] Qdrant Semantic search found %d matches in %.3fs", len(semantic_ids), time.perf_counter() - t_sem)
            except Exception as e:
                logger.warning("[SearchService] Qdrant semantic search failed in search_listings: %s", e)

        # Execute both SQL Lexical query and Qdrant Semantic search concurrently
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(run_lexical),
                executor.submit(run_semantic)
            ]
            concurrent.futures.wait(futures)

        # Fetch semantic listing records sequentially using the DB session
        semantic_items = []
        if semantic_ids:
            try:
                t_fetch = time.perf_counter()
                fetched_items = self.listing_db.find_by_ids(semantic_ids, tenant_id=current_user.tenant_id)
                id_to_item = {item.id: item for item in fetched_items}
                semantic_items = [id_to_item[lid] for lid in semantic_ids if lid in id_to_item]
                logger.info("[SearchService] Fetched %d semantic listings from DB in %.3fs", len(semantic_items), time.perf_counter() - t_fetch)
            except Exception as e:
                logger.warning("[SearchService] Failed to fetch semantic items by IDs: %s", e)

        # Luồng 3: Gộp kết quả (Deduplicate)
        # Giữ nguyên thứ tự của SQL Lexical search (List A) trước, 
        # sau đó chèn thêm các kết quả từ Vector Semantic search (List B) chưa xuất hiện trong List A.
        seen_ids = {item.id for item in lexical_items}
        merged_items = list(lexical_items)
        for item in semantic_items:
            if item.id not in seen_ids:
                merged_items.append(item)
                seen_ids.add(item.id)

        # Trả về kết quả
        search_query_id = None
        if self.search_db is not None and isinstance(payload, SearchRequest):
            search_query_id = self._write_query_log(current_user, payload, filters)

        return SearchResult(
            items=[SearchResultItem.model_validate(item) for item in merged_items],
            total=len(merged_items),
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
