"""Unit tests cho EmbeddingService (app/orchestrator/embedding.py).

Các tests có marker @pytest.mark.integration cần GEMINI_API_KEY thật.
Các tests còn lại chạy hoàn toàn offline với mock.
"""
from __future__ import annotations

import os
from unittest.mock import MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def mock_gemini_response():
    """Trả về một embedding vector giả 768 chiều."""
    fake_embedding = MagicMock()
    fake_embedding.values = [0.1] * 768
    fake_response = MagicMock()
    fake_response.embeddings = [fake_embedding]
    return fake_response


# ---------------------------------------------------------------------------
# Unit tests — chạy offline với mock
# ---------------------------------------------------------------------------

class TestEmbeddingServiceUnit:
    """Unit tests cho EmbeddingService bằng mock, không cần API key thật."""

    def test_singleton_returns_same_instance(self):
        """get_instance() phải trả về cùng một object."""
        from app.orchestrator.embedding import EmbeddingService

        # Reset singleton cho test isolation
        EmbeddingService._instance = None

        with patch("app.orchestrator.embedding.genai") as mock_genai, \
             patch("app.core.config.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                embedding_model="models/gemini-embedding-2",
                gemini_api_key="test_key"
            )
            mock_client = MagicMock()
            mock_genai.Client.return_value = mock_client

            instance1 = EmbeddingService.get_instance()
            instance2 = EmbeddingService.get_instance()
            assert instance1 is instance2

        EmbeddingService._instance = None

    def test_encode_returns_list_of_vectors(self, mock_gemini_response):
        """encode() phải trả về list[list[float]] đúng chiều."""
        from app.orchestrator.embedding import EmbeddingService

        EmbeddingService._instance = None
        with patch("app.orchestrator.embedding.genai") as mock_genai, \
             patch("app.core.config.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                embedding_model="models/gemini-embedding-2",
                gemini_api_key="test_key"
            )
            mock_client = MagicMock()
            mock_client.models.embed_content.return_value = mock_gemini_response
            mock_genai.Client.return_value = mock_client

            service = EmbeddingService.get_instance()
            result = service.encode(["Tìm nhà 3 tỷ ở Thủ Đức"])

        assert isinstance(result, list)
        assert len(result) == 1
        assert len(result[0]) == 768
        EmbeddingService._instance = None

    def test_encode_single_returns_flat_vector(self, mock_gemini_response):
        """encode_single() phải trả về list[float]."""
        from app.orchestrator.embedding import EmbeddingService

        EmbeddingService._instance = None
        with patch("app.orchestrator.embedding.genai") as mock_genai, \
             patch("app.core.config.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                embedding_model="models/gemini-embedding-2",
                gemini_api_key="test_key"
            )
            mock_client = MagicMock()
            mock_client.models.embed_content.return_value = mock_gemini_response
            mock_genai.Client.return_value = mock_client

            service = EmbeddingService.get_instance()
            result = service.encode_single("Nhà 3 tỷ Thủ Đức")

        assert isinstance(result, list)
        assert len(result) == 768
        assert all(isinstance(v, float) for v in result)
        EmbeddingService._instance = None

    def test_encode_empty_list_returns_empty(self):
        """encode([]) phải trả về [] mà không gọi API."""
        from app.orchestrator.embedding import EmbeddingService

        EmbeddingService._instance = None
        with patch("app.orchestrator.embedding.genai") as mock_genai, \
             patch("app.core.config.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                embedding_model="models/gemini-embedding-2",
                gemini_api_key="test_key"
            )
            mock_client = MagicMock()
            mock_genai.Client.return_value = mock_client

            service = EmbeddingService.get_instance()
            result = service.encode([])

        assert result == []
        mock_client.models.embed_content.assert_not_called()
        EmbeddingService._instance = None

    def test_encode_api_failure_returns_zero_vectors(self):
        """Khi API lỗi, encode() phải trả về vector 0 thay vì throw exception."""
        from app.orchestrator.embedding import EmbeddingService

        EmbeddingService._instance = None
        with patch("app.orchestrator.embedding.genai") as mock_genai, \
             patch("app.core.config.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                embedding_model="models/gemini-embedding-2",
                gemini_api_key="test_key"
            )
            mock_client = MagicMock()
            mock_client.models.embed_content.side_effect = Exception("API timeout")
            mock_genai.Client.return_value = mock_client

            service = EmbeddingService.get_instance()
            result = service.encode(["some text"])

        # Fallback: trả về zero vector, không throw
        assert len(result) == 1
        assert result[0] == [0.0] * 768
        EmbeddingService._instance = None

    def test_dimension_property_is_768(self):
        """EmbeddingService.dimension phải bằng 768."""
        from app.orchestrator.embedding import EmbeddingService

        EmbeddingService._instance = None
        with patch("app.orchestrator.embedding.genai") as mock_genai, \
             patch("app.core.config.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                embedding_model="models/gemini-embedding-2",
                gemini_api_key="test_key"
            )
            mock_genai.Client.return_value = MagicMock()

            service = EmbeddingService.get_instance()
            assert service.dimension == 768
        EmbeddingService._instance = None

    def test_encode_batch_processes_multiple_texts(self, mock_gemini_response):
        """encode() với nhiều texts phải trả về số vector bằng số texts."""
        from app.orchestrator.embedding import EmbeddingService

        EmbeddingService._instance = None
        # Set up response with 2 embeddings
        emb1 = MagicMock()
        emb1.values = [0.1] * 768
        emb2 = MagicMock()
        emb2.values = [0.2] * 768
        batch_response = MagicMock()
        batch_response.embeddings = [emb1, emb2]

        with patch("app.orchestrator.embedding.genai") as mock_genai, \
             patch("app.core.config.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                embedding_model="models/gemini-embedding-2",
                gemini_api_key="test_key"
            )
            mock_client = MagicMock()
            mock_client.models.embed_content.return_value = batch_response
            mock_genai.Client.return_value = mock_client

            service = EmbeddingService.get_instance()
            result = service.encode(["Text 1", "Text 2"])

        assert len(result) == 2
        assert len(result[0]) == 768
        assert len(result[1]) == 768
        EmbeddingService._instance = None


# ---------------------------------------------------------------------------
# Integration tests — cần GEMINI_API_KEY thật trong môi trường
# ---------------------------------------------------------------------------

@pytest.mark.integration
@pytest.mark.skipif(
    not os.environ.get("GEMINI_API_KEY"),
    reason="Cần GEMINI_API_KEY để chạy integration test thật"
)
class TestEmbeddingServiceIntegration:
    """Integration tests gọi Gemini API thật. Chạy khi có API key hợp lệ."""

    def setup_method(self):
        from app.orchestrator.embedding import EmbeddingService
        EmbeddingService._instance = None

    def teardown_method(self):
        from app.orchestrator.embedding import EmbeddingService
        EmbeddingService._instance = None

    def test_encode_returns_correct_dimension(self):
        """Embedding thật phải có 768 chiều."""
        from app.orchestrator.embedding import EmbeddingService

        service = EmbeddingService.get_instance()
        result = service.encode_single("Tìm nhà 3 tỷ ở Thủ Đức")

        assert isinstance(result, list)
        assert len(result) == 768
        assert all(isinstance(v, float) for v in result)

    def test_encode_different_texts_produce_different_vectors(self):
        """Hai đoạn text khác nhau phải cho vector khác nhau."""
        from app.orchestrator.embedding import EmbeddingService

        service = EmbeddingService.get_instance()
        v1 = service.encode_single("Nhà đẹp Thủ Đức")
        v2 = service.encode_single("Đất nền Bình Chánh")

        assert v1 != v2

    def test_similar_texts_produce_high_similarity(self):
        """Hai đoạn text ngữ nghĩa gần nhau phải có cosine similarity cao."""
        from app.orchestrator.embedding import EmbeddingService

        service = EmbeddingService.get_instance()
        # Kiểm tra trước khi gọi similarity để tránh lỗi khi API key hết hạn
        vecs = service.encode(["Tìm nhà 3 phòng ngủ", "Cần mua nhà có 3 phòng ngủ"])
        if len(vecs) < 2 or all(v == 0.0 for v in vecs[0]):
            pytest.skip("API key có vẻ đã hết hạn hoặc không hoạt động — bỏ qua test similarity")

        score = service.similarity(
            "Tìm nhà 3 phòng ngủ",
            "Cần mua nhà có 3 phòng ngủ"
        )
        # Cosine similarity với text tương tự phải > 0.8
        assert score > 0.8
