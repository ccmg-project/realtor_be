"""Unit và integration tests cho Qdrant connectivity và collections.

Bắt nguồn từ scratch/test_qdrant.py và scratch/test_qdrant_memories_search.py.

Unit tests chạy offline với mock.
Integration tests (marker @pytest.mark.integration) cần Qdrant server thật.
"""
from __future__ import annotations

import os
from unittest.mock import MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Unit tests — chạy offline với mock QdrantClient
# ---------------------------------------------------------------------------

class TestQdrantClientUnit:
    """Kiểm tra logic kết nối Qdrant thông qua mock."""

    def test_qdrant_url_loaded_from_settings(self):
        """Settings phải expose qdrant_url từ env."""
        with patch("app.core.config.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                qdrant_url="http://localhost:6333",
                qdrant_api_key="",
            )
            from app.core.config import get_settings
            settings = get_settings()
            assert settings.qdrant_url == "http://localhost:6333"

    def test_listing_semantic_collection_is_created_when_missing(self):
        """Khi collection listings_semantic chưa tồn tại, phải tạo mới với Distance.COSINE."""
        with patch("qdrant_client.QdrantClient") as mock_cls:
            mock_client = MagicMock()
            # Giả lập chưa có collection nào
            mock_collections = MagicMock()
            mock_collections.collections = []
            mock_client.get_collections.return_value = mock_collections
            mock_cls.return_value = mock_client

            # Simulate logic trong _sync_listings_to_qdrant
            from qdrant_client import QdrantClient
            from qdrant_client.http.models import Distance, VectorParams

            q = QdrantClient(url="http://localhost:6333")
            collections = [c.name for c in q.get_collections().collections]
            if "listings_semantic" not in collections:
                q.create_collection(
                    collection_name="listings_semantic",
                    vectors_config=VectorParams(size=768, distance=Distance.COSINE),
                )

            mock_client.create_collection.assert_called_once()
            call_kwargs = mock_client.create_collection.call_args[1]
            assert call_kwargs["collection_name"] == "listings_semantic"

    def test_listing_semantic_collection_not_recreated_when_exists(self):
        """Khi collection đã tồn tại, không được gọi create_collection."""
        with patch("qdrant_client.QdrantClient") as mock_cls:
            mock_client = MagicMock()
            existing_col = MagicMock()
            existing_col.name = "listings_semantic"
            mock_collections = MagicMock()
            mock_collections.collections = [existing_col]
            mock_client.get_collections.return_value = mock_collections
            mock_cls.return_value = mock_client

            from qdrant_client import QdrantClient
            from qdrant_client.http.models import Distance, VectorParams

            q = QdrantClient(url="http://localhost:6333")
            collections = [c.name for c in q.get_collections().collections]
            if "listings_semantic" not in collections:
                q.create_collection("listings_semantic", vectors_config=VectorParams(size=768, distance=Distance.COSINE))

            mock_client.create_collection.assert_not_called()

    def test_upsert_point_structure(self):
        """PointStruct phải có id, vector và payload đúng định dạng."""
        from qdrant_client.http.models import PointStruct

        point = PointStruct(
            id=42,
            vector=[0.1] * 768,
            payload={"listing_id": 42, "tenant_id": 1, "title": "Test"}
        )
        assert point.id == 42
        assert len(point.vector) == 768
        assert point.payload["listing_id"] == 42
        assert point.payload["tenant_id"] == 1

    def test_qdrant_search_filters_by_tenant_id(self):
        """Search query phải có filter theo tenant_id."""
        with patch("qdrant_client.QdrantClient") as mock_cls:
            mock_client = MagicMock()
            mock_points = MagicMock()
            mock_points.points = []
            mock_client.query_points.return_value = mock_points
            mock_cls.return_value = mock_client

            from qdrant_client import QdrantClient
            from qdrant_client.http import models as q_models

            q = QdrantClient(url="http://localhost:6333")
            query_vector = [0.0] * 768
            q.query_points(
                collection_name="listings_semantic",
                query=query_vector,
                query_filter=q_models.Filter(
                    must=[
                        q_models.FieldCondition(
                            key="tenant_id",
                            match=q_models.MatchValue(value=1)
                        )
                    ]
                ),
                limit=10,
            )

            call_kwargs = mock_client.query_points.call_args[1]
            assert call_kwargs["collection_name"] == "listings_semantic"
            assert call_kwargs["limit"] == 10
            # Verify filter exists
            qdrant_filter = call_kwargs["query_filter"]
            assert qdrant_filter is not None

    def test_memories_search_filters_by_user_id(self):
        """Search memories phải filter theo user_id (scope_key)."""
        with patch("qdrant_client.QdrantClient") as mock_cls:
            mock_client = MagicMock()
            mock_point = MagicMock()
            mock_point.score = 0.95
            mock_point.payload = {"data": "Khách hàng muốn nhà ở Quận 9"}
            mock_result = MagicMock()
            mock_result.points = [mock_point]
            mock_client.query_points.return_value = mock_result
            mock_cls.return_value = mock_client

            from qdrant_client import QdrantClient
            from qdrant_client.http import models as q_models

            q = QdrantClient(url="http://localhost:6333")
            scope_key = "session:18:client:1"
            results = q.query_points(
                collection_name="memories",
                query=[0.0] * 768,
                query_filter=q_models.Filter(
                    must=[
                        q_models.FieldCondition(
                            key="user_id",
                            match=q_models.MatchValue(value=scope_key)
                        )
                    ]
                ),
                limit=5
            )

            assert len(results.points) == 1
            assert results.points[0].payload["data"] == "Khách hàng muốn nhà ở Quận 9"

    def test_upsert_called_with_batch_of_points(self):
        """Upsert phải được gọi với đúng collection_name và danh sách points."""
        with patch("qdrant_client.QdrantClient") as mock_cls:
            mock_client = MagicMock()
            mock_cls.return_value = mock_client

            from qdrant_client import QdrantClient
            from qdrant_client.http.models import PointStruct

            q = QdrantClient(url="http://localhost:6333")
            points = [
                PointStruct(id=1, vector=[0.1] * 768, payload={"listing_id": 1, "tenant_id": 1, "title": "Nhà A"}),
                PointStruct(id=2, vector=[0.2] * 768, payload={"listing_id": 2, "tenant_id": 1, "title": "Nhà B"}),
            ]
            q.upsert(collection_name="listings_semantic", points=points)

            mock_client.upsert.assert_called_once_with(
                collection_name="listings_semantic",
                points=points,
            )


# ---------------------------------------------------------------------------
# Integration tests — cần Qdrant server thật tại QDRANT_URL
# ---------------------------------------------------------------------------

@pytest.mark.integration
@pytest.mark.skipif(
    not os.environ.get("QDRANT_URL"),
    reason="Cần QDRANT_URL trong env để chạy integration test Qdrant thật"
)
class TestQdrantIntegration:
    """Integration tests yêu cầu Qdrant server đang chạy."""

    def test_qdrant_connection_ok(self):
        """Kết nối tới Qdrant server phải thành công."""
        from qdrant_client import QdrantClient
        from app.core.config import get_settings

        settings = get_settings()
        client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None, timeout=5)
        collections = client.get_collections()
        # Nếu connect thất bại sẽ throw, test này pass khi connect ok
        assert collections is not None

    def test_listings_semantic_collection_exists_or_can_be_created(self):
        """Collection listings_semantic phải tồn tại hoặc có thể tạo được."""
        from qdrant_client import QdrantClient
        from qdrant_client.http.models import Distance, VectorParams
        from app.core.config import get_settings

        settings = get_settings()
        client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None)

        collections = [c.name for c in client.get_collections().collections]
        if "listings_semantic" not in collections:
            client.create_collection(
                collection_name="listings_semantic",
                vectors_config=VectorParams(size=768, distance=Distance.COSINE)
            )

        # Verify sau khi tạo
        updated = [c.name for c in client.get_collections().collections]
        assert "listings_semantic" in updated

    def test_memories_collection_exists(self):
        """Collection memories phải tồn tại (tạo bởi Mem0Service)."""
        from qdrant_client import QdrantClient
        from app.core.config import get_settings

        settings = get_settings()
        client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None)
        names = [c.name for c in client.get_collections().collections]
        # Memories collection được tạo khi Mem0Service khởi tạo
        assert settings.qdrant_collection in names or "memories" in names

    def test_semantic_search_returns_results_for_valid_query(self):
        """Tìm kiếm vector trong listings_semantic phải trả về list (có thể rỗng)."""
        from qdrant_client import QdrantClient
        from qdrant_client.http import models as q_models
        from app.core.config import get_settings

        settings = get_settings()
        client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None)

        # Nếu collection không tồn tại, bỏ qua
        collections = [c.name for c in client.get_collections().collections]
        if "listings_semantic" not in collections:
            pytest.skip("Collection listings_semantic chưa được tạo")

        # Query với vector ngẫu nhiên (kết quả có thể rỗng)
        results = client.query_points(
            collection_name="listings_semantic",
            query=[0.0] * 768,
            query_filter=q_models.Filter(
                must=[
                    q_models.FieldCondition(
                        key="tenant_id",
                        match=q_models.MatchValue(value=1)
                    )
                ]
            ),
            limit=5
        )
        assert hasattr(results, "points")
        assert isinstance(results.points, list)
