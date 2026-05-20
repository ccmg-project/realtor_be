"""Context assembly step for chat orchestration."""
from __future__ import annotations

from app.models.user import User
from app.schemas.search import SearchRequest
from app.orchestrator.state.chat_state import ChatOrchestrationState
from app.services.client import ClientService
from app.services.search import SearchService


def assemble_context(
    client_service: ClientService,
    search_service: SearchService,
    state: ChatOrchestrationState,
) -> ChatOrchestrationState:
    # Retrieve the user object from the database session to satisfy service requirements
    user = client_service.db.session.get(User, state.broker_user_id)
    if not user:
        user = User(id=state.broker_user_id, tenant_id=state.tenant_id)

    if state.client_id is not None:
        client_context = client_service.get_client_context(user, state.client_id)
        state.set_context("client", client_context.model_dump())
        state.append_trace("context_assembler.client", client_id=state.client_id)

    if state.message_text.strip():
        search_payload = SearchRequest(
            query_text=state.message_text,
            client_id=state.client_id,
            session_id=state.session_id,
        )
        search_result = search_service.search_listings(user, search_payload)
        state.set_context("search", search_result.model_dump())
        state.append_trace("context_assembler.search", total=search_result.total)

    return state
