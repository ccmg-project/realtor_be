"""Context assembly steps for chat orchestration.

Provides three variants based on intent:
- assemble_search_context: Fetch search results only (for search, price_check)
- assemble_client_context: Fetch client info only (for client_info)
- assemble_full_context: Fetch both client + search (for consult)
"""
from __future__ import annotations

from app.models.user import User
from app.schemas.search import SearchRequest
from app.orchestrator.chat_state import ChatOrchestrationState
from app.services.client import ClientService
from app.services.search import SearchService


def _get_user(client_service: ClientService, state: ChatOrchestrationState) -> User:
    """Retrieve the broker user from DB, raise if not found."""
    user = client_service.db.session.get(User, state.broker_user_id)
    if not user:
        raise ValueError(f"Broker user not found: {state.broker_user_id}")
    return user


def assemble_search_context(
    client_service: ClientService,
    search_service: SearchService,
    state: ChatOrchestrationState,
) -> ChatOrchestrationState:
    """Fetch search results only. Used for 'search' and 'price_check' intents."""
    user = _get_user(client_service, state)

    if state.message_text.strip():
        filters = state.extracted_filters.copy()
        filters["status"] = "active"
        
        search_payload = SearchRequest(
            query_text=state.message_text,
            client_id=state.client_id,
            session_id=state.session_id,
            **filters
        )
        search_result = search_service.search_listings(user, search_payload)
        state.search_context = search_result.model_dump(mode="json")
        state.append_trace("context_assembler.search", total=search_result.total)

    return state


def assemble_client_context(
    client_service: ClientService,
    search_service: SearchService,
    state: ChatOrchestrationState,
) -> ChatOrchestrationState:
    """Fetch client info only. Used for 'client_info' intent."""
    user = _get_user(client_service, state)

    if state.client_id is not None:
        client_context = client_service.get_client_context(user, state.client_id)
        state.client_context = client_context.model_dump(mode="json")
        state.append_trace("context_assembler.client", client_id=state.client_id)

    return state


def assemble_full_context(
    client_service: ClientService,
    search_service: SearchService,
    state: ChatOrchestrationState,
) -> ChatOrchestrationState:
    """Fetch both client info and search results. Used for 'consult' intent."""
    user = _get_user(client_service, state)

    if state.client_id is not None:
        client_context = client_service.get_client_context(user, state.client_id)
        state.client_context = client_context.model_dump(mode="json")
        state.append_trace("context_assembler.client", client_id=state.client_id)

    if state.message_text.strip():
        filters = state.extracted_filters.copy()
        filters["status"] = "active"
        
        search_payload = SearchRequest(
            query_text=state.message_text,
            client_id=state.client_id,
            session_id=state.session_id,
            **filters
        )
        search_result = search_service.search_listings(user, search_payload)
        state.search_context = search_result.model_dump(mode="json")
        state.append_trace("context_assembler.search", total=search_result.total)

    return state
