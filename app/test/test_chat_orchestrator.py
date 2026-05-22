from __future__ import annotations

import os
import time
from unittest.mock import MagicMock, patch
import pytest

from app.database.session import get_session
from app.models import User, ChatSession
from app.schemas.chat import ChatMessageCreate, ChatSessionCreate
from app.repositories.chat_repository import ChatDatabaseService
from app.repositories.client_repository import ClientDatabaseService
from app.repositories.listing_repository import ListingDatabaseService
from app.repositories.search_repository import SearchDatabaseService
from app.repositories.audit_repository import AuditDatabaseService
from app.services.chat import ChatService
from app.services.client import ClientService
from app.services.search import SearchService
from app.orchestrator.chat_state import ChatOrchestrationState


class TestChatOrchestratorUnit:
    @patch("app.orchestrator.llm_orchestrator.build_chat_graph")
    @patch("app.orchestrator.llm_orchestrator.ModelRouter")
    def test_orchestrate_message_unit(self, mock_router_cls, mock_build_chat_graph):
        """Unit test for chat service message orchestration with mocked graph."""
        # 1. Mock DB Session
        mock_session = MagicMock()
        
        # 2. Mock repositories
        chat_db = MagicMock()
        client_db = MagicMock()
        listing_db = MagicMock()
        search_db = MagicMock()
        audit_db = MagicMock()

        # Mock finding user/session in DB
        mock_user = User(id=1, tenant_id=1, email="test@realtor.ai")
        mock_chat_session = ChatSession(id=123, tenant_id=1, broker_user_id=1, status="active")
        
        chat_db.find_session_by_id.return_value = mock_chat_session
        chat_db.create.side_effect = lambda data: MagicMock(**data, id=999)

        # 3. Setup services
        client_service = ClientService(client_db)
        search_service = SearchService(listing_db, search_db)
        
        mock_graph = MagicMock()
        mock_build_chat_graph.return_value = mock_graph
        
        # Mock orchestrator graph invocation response
        mock_graph.invoke.return_value = ChatOrchestrationState(
            session_id=123,
            tenant_id=1,
            broker_user_id=1,
            client_id=None,
            message_text="Tìm nhà 7 tỷ",
            response_text="Tôi tìm thấy 3 căn nhà",
            trace_meta={"steps": [{"step": "Mock LLM", "latency_ms": 10}]}
        )

        chat_service = ChatService(chat_db, client_service, search_service, audit_db)

        # 4. Orchestrate
        payload = ChatMessageCreate(
            session_id=123,
            message_type="text",
            content="Tìm nhà 7 tỷ",
            meta_data={}
        )
        response_msg = chat_service.orchestrate_message(mock_user, payload)

        # 5. Asserts
        assert response_msg is not None
        assert response_msg.content == "Tôi tìm thấy 3 căn nhà"
        assert response_msg.meta_data == {"steps": [{"step": "Mock LLM", "latency_ms": 10}]}
        
        # Check user message creation
        chat_db.create.assert_any_call({
            "session_id": 123,
            "sender_type": "user",
            "sender_user_id": 1,
            "message_type": "text",
            "content": "Tìm nhà 7 tỷ",
            "meta_data": {},
        })
        # Check assistant message creation
        chat_db.create.assert_any_call({
            "session_id": 123,
            "sender_type": "assistant",
            "sender_user_id": 1,
            "message_type": "text",
            "content": "Tôi tìm thấy 3 căn nhà",
            "meta_data": {"steps": [{"step": "Mock LLM", "latency_ms": 10}]},
        })
        chat_db.commit.assert_called()


@pytest.mark.integration
@pytest.mark.skipif(
    not os.environ.get("GEMINI_API_KEY") or not os.environ.get("QDRANT_URL"),
    reason="Integration test requires GEMINI_API_KEY and QDRANT_URL"
)
def test_chat_orchestrator_integration(db_session):
    """Integration test executing the actual chat graph with DB and external services."""
    # Find or seed user
    user = db_session.query(User).filter_by(tenant_id=1).first()
    if not user:
        # Create temporary broker user
        user = User(
            tenant_id=1,
            email="test_orchestrator@example.com",
            full_name="Orchestrator Test User",
            status="active",
            password_hash="fakehash"
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

    # Initialize services
    chat_db = ChatDatabaseService(db_session)
    client_db = ClientDatabaseService(db_session)
    listing_db = ListingDatabaseService(db_session)
    search_db = SearchDatabaseService(db_session)
    audit_db = AuditDatabaseService(db_session)
    
    client_service = ClientService(client_db)
    search_service = SearchService(listing_db, search_db)
    chat_service = ChatService(chat_db, client_service, search_service, audit_db)

    # Create chat session
    payload = ChatSessionCreate(
        title="Integration Test Session",
        client_id=None,
        context_json={}
    )
    chat_session = chat_service.create_session(user, payload)
    assert chat_session.id is not None

    # Send chat message to orchestrator
    message_payload = ChatMessageCreate(
        session_id=chat_session.id,
        message_type="text",
        content="Tìm giúp tôi nhà tầm 7 tỷ ở Bình Tân có 4 phòng ngủ",
        meta_data={}
    )
    
    t0 = time.perf_counter()
    response_msg = chat_service.orchestrate_message(user, message_payload)
    t1 = time.perf_counter()
    
    # Assert assistant response
    assert response_msg is not None
    assert response_msg.session_id == chat_session.id
    assert response_msg.sender_type == "assistant"
    assert len(response_msg.content) > 0
    assert "steps" in (response_msg.meta_data or {})
    
    # Cleanup session
    db_session.delete(chat_session)
    db_session.commit()
