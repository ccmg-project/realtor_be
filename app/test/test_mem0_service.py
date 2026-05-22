from __future__ import annotations

import os
from unittest.mock import MagicMock, patch
import pytest

from app.orchestrator.memory.mem0_service import Mem0Service, deterministic_uuid_context

# Reset singleton between tests
@pytest.fixture(autouse=True)
def reset_mem0_service_singleton():
    Mem0Service._instance = None
    yield
    Mem0Service._instance = None


class TestMem0ServiceUnit:
    @patch("app.orchestrator.memory.mem0_service.Memory.from_config")
    @patch("qdrant_client.QdrantClient")
    def test_init_and_index_creation(self, mock_qdrant_client, mock_memory_from_config):
        """Test initialization and Qdrant index creation."""
        mock_q_client = MagicMock()
        mock_qdrant_client.return_value = mock_q_client
        mock_memory = MagicMock()
        mock_memory_from_config.return_value = mock_memory

        service = Mem0Service()

        assert service._initialized is True
        mock_memory_from_config.assert_called_once()
        # Verify indexes are created
        assert mock_q_client.create_payload_index.call_count >= 4


    @patch("app.orchestrator.memory.mem0_service.Memory.from_config")
    @patch("qdrant_client.QdrantClient")
    def test_build_scope_key(self, mock_qdrant_client, mock_memory_from_config):
        """Test building scope key."""
        service = Mem0Service()
        assert service.build_scope_key(23, 45) == "session:23:client:45"
        assert service.build_scope_key(23, None) == "session:23:client:none"


    @patch("app.orchestrator.memory.mem0_service.Memory.from_config")
    @patch("qdrant_client.QdrantClient")
    @patch("app.orchestrator.embedding.EmbeddingService")
    def test_search_direct_qdrant(self, mock_embedding_service_cls, mock_qdrant_client, mock_memory_from_config):
        """Test search calls Qdrant query_points directly and parses results correctly."""
        mock_q_client = MagicMock()
        mock_qdrant_client.return_value = mock_q_client
        
        mock_embed_instance = MagicMock()
        mock_embed_instance.encode_single.return_value = [0.1] * 768
        mock_embedding_service_cls.get_instance.return_value = mock_embed_instance

        # Mock direct Qdrant search results
        mock_point_1 = MagicMock()
        mock_point_1.payload = {"data": "User likes quiet rooms"}
        mock_point_2 = MagicMock()
        mock_point_2.payload = {"text": "Budget is 7 billion"}
        mock_query_result = MagicMock()
        mock_query_result.points = [mock_point_1, mock_point_2]
        mock_q_client.query_points.return_value = mock_query_result

        service = Mem0Service()
        results = service.search("budget", "session:23:client:none")

        assert results == ["User likes quiet rooms", "Budget is 7 billion"]
        mock_q_client.query_points.assert_called_once()
        mock_embed_instance.encode_single.assert_called_once_with("budget")


    @patch("app.orchestrator.memory.mem0_service.Memory.from_config")
    @patch("qdrant_client.QdrantClient")
    @patch("app.orchestrator.embedding.EmbeddingService")
    def test_search_fallback_to_mem0(self, mock_embedding_service_cls, mock_qdrant_client, mock_memory_from_config):
        """Test search falls back to memory.search when direct Qdrant query fails."""
        mock_q_client = MagicMock()
        mock_q_client.query_points.side_effect = Exception("Qdrant Query Failed")
        mock_qdrant_client.return_value = mock_q_client
        
        mock_embed_instance = MagicMock()
        mock_embed_instance.encode_single.return_value = [0.1] * 768
        mock_embedding_service_cls.get_instance.return_value = mock_embed_instance

        mock_memory = MagicMock()
        mock_memory.search.return_value = [
            {"memory": "Fallback memory content 1"},
            "Fallback memory content 2"
        ]
        mock_memory_from_config.return_value = mock_memory

        service = Mem0Service()
        results = service.search("budget", "session:23:client:none")

        assert results == ["Fallback memory content 1", "Fallback memory content 2"]
        mock_memory.search.assert_called_once_with("budget", filters={"user_id": "session:23:client:none"})


    @patch("app.orchestrator.memory.mem0_service.Memory.from_config")
    @patch("qdrant_client.QdrantClient")
    def test_add_memory(self, mock_qdrant_client, mock_memory_from_config):
        """Test add memory with patches and metadata."""
        mock_memory = MagicMock()
        mock_memory_from_config.return_value = mock_memory

        service = Mem0Service()
        service.add("User looks for 4 bedrooms", session_id=23, client_id=None, broker_user_id=1)

        mock_memory.add.assert_called_once_with(
            "User looks for 4 bedrooms",
            user_id="session:23:client:none",
            metadata={
                "session_id": "23",
                "client_id": "none",
                "broker_user_id": "1"
            },
            infer=False
        )


    @patch("app.orchestrator.memory.mem0_service.Memory.from_config")
    @patch("qdrant_client.QdrantClient")
    def test_get_all_memories(self, mock_qdrant_client, mock_memory_from_config):
        """Test get_all returns list of memories."""
        mock_memory = MagicMock()
        mock_memory.get_all.return_value = {
            "results": [
                {"id": "uuid-1", "memory": "Prefers ground floor"},
                {"id": "uuid-2", "memory": "Wants to buy soon"}
            ]
        }
        mock_memory_from_config.return_value = mock_memory

        service = Mem0Service()
        results = service.get_all(23, None)

        assert len(results) == 2
        assert results[0]["memory"] == "Prefers ground floor"
        mock_memory.get_all.assert_called_once_with(filters={"user_id": "session:23:client:none"})


    @patch("app.orchestrator.memory.mem0_service.Memory.from_config")
    @patch("qdrant_client.QdrantClient")
    def test_delete_memory(self, mock_qdrant_client, mock_memory_from_config):
        """Test delete specific memory."""
        mock_memory = MagicMock()
        mock_memory_from_config.return_value = mock_memory

        service = Mem0Service()
        success = service.delete_memory("uuid-1")

        assert success is True
        mock_memory.delete.assert_called_once_with("uuid-1")


@pytest.mark.integration
@pytest.mark.skipif(
    not os.environ.get("GEMINI_API_KEY") or not os.environ.get("QDRANT_URL"),
    reason="Integration test requires GEMINI_API_KEY and QDRANT_URL"
)
def test_mem0_service_integration():
    """Test actual integration of Mem0Service with Gemini and Qdrant."""
    service = Mem0Service()
    session_id = 99999
    client_id = 88888
    broker_user_id = 77777

    # Add a memory
    content = "The customer is looking for a villa in District 2."
    add_res = service.add(
        content,
        session_id=session_id,
        client_id=client_id,
        broker_user_id=broker_user_id
    )
    assert add_res is not None

    scope_key = service.build_scope_key(session_id, client_id)

    # Search memory
    search_res = service.search("villa District 2", scope_key)
    assert len(search_res) > 0
    assert any("District 2" in item or "villa" in item.lower() for item in search_res)

    # Get all memories
    all_memories = service.get_all(session_id, client_id)
    assert len(all_memories) > 0
    memory_id = all_memories[0]["id"]

    # Delete memory
    del_res = service.delete_memory(memory_id)
    assert del_res is True
