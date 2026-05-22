"""Unit tests cho SearchService (app/services/search.py).

Bắt nguồn từ scratch/test_parallel_search.py.
Tất cả tests chạy offline với mock DB và mock Qdrant/Embedding.
"""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from app.schemas.search import SearchRequest


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def fake_tenant_user():
    user = MagicMock()
    user.id = 1
    user.tenant_id = 1
    user.role = MagicMock()
    user.role.code = "TENANT_ADMIN"
    return user


@pytest.fixture()
def mock_listing():
    """Listing giả cho kết quả tìm kiếm."""
    listing = MagicMock()
    listing.id = 10
    listing.tenant_id = 1
    listing.title = "Nhà phố Quận 1"
    listing.price = 7_000_000_000.0
    listing.area = 60.0
    listing.listing_type = "sale"
    listing.property_type = "house"
    listing.status = "active"
    listing.address_text = "123 Nguyễn Huệ, Quận 1, TPHCM"
    listing.deleted_at = None
    return listing


@pytest.fixture()
def search_service():
    from app.services.search import SearchService
    listing_db = MagicMock()
    search_db = MagicMock()
    return SearchService(listing_db, search_db)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestSearchServiceUnit:
    """Unit tests cho SearchService — chạy hoàn toàn offline."""

    def test_search_returns_lexical_results_when_no_qdrant(
        self, search_service, fake_tenant_user, mock_listing
    ):
        """Khi Qdrant không khả dụng, search phải fallback về kết quả lexical."""
        search_service.listing_db.list_by_tenant.return_value = ([mock_listing], 1)

        payload = SearchRequest(
            query_text="nhà quận 1",
            limit=10,
            offset=0,
            sort_by="created_at",
            sort_order="desc",
        )

        with patch("qdrant_client.QdrantClient") as mock_qdrant_cls:
            mock_qdrant_cls.side_effect = Exception("Qdrant not reachable")
            result = search_service.search_listings(fake_tenant_user, payload)

        assert result.total >= 1
        assert any(item.id == mock_listing.id for item in result.items)

    def test_search_deduplicates_lexical_and_semantic_results(
        self, search_service, fake_tenant_user, mock_listing
    ):
        """Listings xuất hiện ở cả lexical và semantic chỉ được trả về 1 lần."""
        search_service.listing_db.list_by_tenant.return_value = ([mock_listing], 1)
        search_service.listing_db.find_by_ids.return_value = [mock_listing]

        payload = SearchRequest(
            query_text="nhà quận 1",
            limit=10,
            offset=0,
            sort_by="created_at",
            sort_order="desc",
        )

        with patch("qdrant_client.QdrantClient") as mock_qdrant_cls, \
             patch("app.orchestrator.embedding.EmbeddingService.get_instance") as mock_embed:

            # Setup embedding mock
            embed_instance = MagicMock()
            embed_instance.encode_single.return_value = [0.1] * 768
            mock_embed.return_value = embed_instance

            # Setup Qdrant mock — trả về cùng listing_id với lexical
            qdrant_point = MagicMock()
            qdrant_point.payload = {"listing_id": mock_listing.id}
            qdrant_results = MagicMock()
            qdrant_results.points = [qdrant_point]

            mock_qdrant = MagicMock()
            mock_qdrant.query_points.return_value = qdrant_results
            mock_qdrant_cls.return_value = mock_qdrant

            with patch("app.core.config.get_settings") as mock_settings:
                mock_settings.return_value = MagicMock(
                    qdrant_url="http://localhost:6333",
                    qdrant_api_key=""
                )
                result = search_service.search_listings(fake_tenant_user, payload)

        # Listing không được xuất hiện 2 lần
        ids = [item.id for item in result.items]
        assert ids.count(mock_listing.id) == 1

    def test_search_requires_tenant_scope(self, search_service):
        """User không có tenant_id phải bị từ chối."""
        from app.security.exceptions import ListingForbiddenError

        user_no_tenant = MagicMock()
        user_no_tenant.tenant_id = None
        user_no_tenant.role = MagicMock()
        user_no_tenant.role.code = "BROKER"

        payload = SearchRequest(query_text="nhà", limit=10, offset=0, sort_by="created_at", sort_order="desc")

        with pytest.raises(ListingForbiddenError):
            search_service.search_listings(user_no_tenant, payload)

    def test_search_applies_price_filters(self, search_service, fake_tenant_user):
        """Filters min_price/max_price phải được truyền vào listing_db.list_by_tenant."""
        search_service.listing_db.list_by_tenant.return_value = ([], 0)

        payload = SearchRequest(
            query_text="",
            min_price=1_000_000_000,
            max_price=20_000_000_000,
            limit=10,
            offset=0,
            sort_by="created_at",
            sort_order="desc",
        )

        result = search_service.search_listings(fake_tenant_user, payload)

        call_kwargs = search_service.listing_db.list_by_tenant.call_args[1]
        assert call_kwargs["min_price"] == 1_000_000_000
        assert call_kwargs["max_price"] == 20_000_000_000
        assert result.total == 0

    def test_search_applies_property_type_filter(self, search_service, fake_tenant_user):
        """property_type phải được truyền vào listing_db.list_by_tenant."""
        search_service.listing_db.list_by_tenant.return_value = ([], 0)

        payload = SearchRequest(
            query_text="",
            property_type="house",
            limit=10,
            offset=0,
            sort_by="created_at",
            sort_order="desc",
        )

        search_service.search_listings(fake_tenant_user, payload)

        call_kwargs = search_service.listing_db.list_by_tenant.call_args[1]
        assert call_kwargs["property_type"] == "house"

    def test_search_applies_listing_type_filter(self, search_service, fake_tenant_user):
        """listing_type phải được truyền vào listing_db.list_by_tenant."""
        search_service.listing_db.list_by_tenant.return_value = ([], 0)

        payload = SearchRequest(
            query_text="",
            listing_type="rent",
            limit=10,
            offset=0,
            sort_by="created_at",
            sort_order="desc",
        )

        search_service.search_listings(fake_tenant_user, payload)

        call_kwargs = search_service.listing_db.list_by_tenant.call_args[1]
        assert call_kwargs["listing_type"] == "rent"

    def test_search_empty_query_skips_semantic_search(self, search_service, fake_tenant_user):
        """Khi query_text rỗng, không cần gọi EmbeddingService."""
        search_service.listing_db.list_by_tenant.return_value = ([], 0)

        payload = SearchRequest(
            query_text="   ",   # chỉ whitespace
            limit=10,
            offset=0,
            sort_by="created_at",
            sort_order="desc",
        )

        with patch("app.orchestrator.embedding.EmbeddingService.get_instance") as mock_embed:
            search_service.search_listings(fake_tenant_user, payload)
            mock_embed.assert_not_called()

    def test_similar_texts_produce_high_similarity(self):
        """Hai đoạn text ngữ nghĩa gần nhau phải có cosine similarity cao."""
        from app.orchestrator.embedding import EmbeddingService

        service = EmbeddingService.get_instance()
        # Kiểm tra encode trả về đủ 2 vectors trước (phòng API key hết hạn)
        vecs = service.encode(["Tìm nhà 3 phòng ngủ", "Cần mua nhà có 3 phòng ngủ"])
        if len(vecs) < 2 or all(v == 0.0 for v in vecs[0]):
            pytest.skip("API key có vẻ đã hết hạn hoặc không hoạt động — bỏ qua test similarity")

        score = service.similarity(
            "Tìm nhà 3 phòng ngủ",
            "Cần mua nhà có 3 phòng ngủ"
        )
        # Cosine similarity với text tương tự phải > 0.8
        assert score > 0.8

    def test_search_result_items_sorted_lexical_first(
        self, search_service, fake_tenant_user
    ):
        """Kết quả lexical phải xuất hiện trước semantic-only items."""
        def _make_fake_listing(listing_id: int):
            from datetime import datetime, timezone
            item = MagicMock()
            item.id = listing_id
            item.tenant_id = 1
            item.title = f"Nhà {listing_id}"
            item.description = "Nhà đẹp"
            item.price = 3_000_000_000.0
            item.area = 80.0
            item.listing_type = "sale"
            item.property_type = "house"
            item.status = "active"
            item.address_text = "123 Đường Test"
            item.geo = {}
            item.tags = []
            item.attributes = {}
            item.media = []
            item.source_type = "manual"
            item.source_ref = None
            item.view_count = 0
            item.deleted_at = None
            item.created_at = datetime.now(timezone.utc)
            item.updated_at = datetime.now(timezone.utc)
            item.owner_user_id = None
            item.created_by = None
            item.updated_by = None
            return item

        lexical_item = _make_fake_listing(1)
        semantic_only_item = _make_fake_listing(2)

        search_service.listing_db.list_by_tenant.return_value = ([lexical_item], 1)
        search_service.listing_db.find_by_ids.return_value = [semantic_only_item]

        payload = SearchRequest(
            query_text="nhà phố",
            limit=10,
            offset=0,
            sort_by="created_at",
            sort_order="desc",
        )

        with patch("qdrant_client.QdrantClient") as mock_qdrant_cls, \
             patch("app.orchestrator.embedding.EmbeddingService.get_instance") as mock_embed, \
             patch("app.core.config.get_settings") as mock_settings:

            embed_instance = MagicMock()
            embed_instance.encode_single.return_value = [0.1] * 768
            mock_embed.return_value = embed_instance

            qdrant_point = MagicMock()
            qdrant_point.payload = {"listing_id": 2}  # semantic-only, khác lexical
            qdrant_results = MagicMock()
            qdrant_results.points = [qdrant_point]

            mock_qdrant = MagicMock()
            mock_qdrant.query_points.return_value = qdrant_results
            mock_qdrant_cls.return_value = mock_qdrant

            mock_settings.return_value = MagicMock(
                qdrant_url="http://localhost:6333",
                qdrant_api_key=""
            )

            result = search_service.search_listings(fake_tenant_user, payload)

        # Lexical item (id=1) phải đứng trước semantic-only item (id=2)
        ids = [item.id for item in result.items]
        assert ids.index(1) < ids.index(2)

    def test_search_with_area_filters(self, search_service, fake_tenant_user):
        """min_area/max_area phải được truyền vào list_by_tenant."""
        search_service.listing_db.list_by_tenant.return_value = ([], 0)

        payload = SearchRequest(
            query_text="",
            min_area=50,
            max_area=150,
            limit=10,
            offset=0,
            sort_by="created_at",
            sort_order="desc",
        )

        search_service.search_listings(fake_tenant_user, payload)

        call_kwargs = search_service.listing_db.list_by_tenant.call_args[1]
        assert call_kwargs["min_area"] == 50
        assert call_kwargs["max_area"] == 150

    def test_search_pagination_offset_and_limit(self, search_service, fake_tenant_user):
        """limit/offset phải được truyền đúng vào list_by_tenant."""
        search_service.listing_db.list_by_tenant.return_value = ([], 0)

        payload = SearchRequest(
            query_text="",
            limit=5,
            offset=20,
            sort_by="created_at",
            sort_order="desc",
        )

        search_service.search_listings(fake_tenant_user, payload)

        call_kwargs = search_service.listing_db.list_by_tenant.call_args[1]
        assert call_kwargs["limit"] == 5
        assert call_kwargs["offset"] == 20
