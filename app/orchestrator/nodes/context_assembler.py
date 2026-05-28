"""Context assembly steps for chat orchestration.

Three variants based on intent:
- assemble_search_context  → search results only   (search, price_check)
- assemble_client_context  → client info only       (client_info)
- assemble_full_context    → client + search        (consult)
"""
from __future__ import annotations

from app.models.user import User
from app.orchestrator.chat_state import ChatOrchestrationState
from app.schemas.search import SearchRequest
from app.services.client import ClientService
from app.services.search import SearchService


def _get_user(client_service: ClientService, state: ChatOrchestrationState) -> User:
    """Retrieve the broker user from DB, raise ValueError if not found."""
    user = client_service.db.session.get(User, state.broker_user_id)
    if not user:
        raise ValueError(f"Broker user not found: {state.broker_user_id}")
    return user


def _fetch_search(
    search_service: SearchService,
    user: User,
    state: ChatOrchestrationState,
) -> None:
    """Run a listing search and store results in *state.search_context*."""
    if not state.message_text.strip():
        return
    filters = {**state.extracted_filters, "status": "active", "limit": 5}
    payload = SearchRequest(
        query_text=state.message_text,
        client_id=state.client_id,
        session_id=state.session_id,
        **filters,
    )
    result = search_service.search_listings(user, payload)
    state.search_context = result.model_dump(mode="json")
    state.append_trace("context_assembler.search", total=result.total)


def _fetch_client(
    client_service: ClientService,
    user: User,
    state: ChatOrchestrationState,
) -> None:
    """Fetch client context and store it in *state.client_context*."""
    if state.client_id is None:
        return
    ctx = client_service.get_client_context(user, state.client_id)
    state.client_context = ctx.model_dump(mode="json")
    state.append_trace("context_assembler.client", client_id=state.client_id)


def assemble_search_context(
    client_service: ClientService,
    search_service: SearchService,
    state: ChatOrchestrationState,
) -> ChatOrchestrationState:
    """Fetch search results only. Used for 'search' and 'price_check' intents."""
    user = _get_user(client_service, state)
    _fetch_search(search_service, user, state)
    return state


def assemble_client_context(
    client_service: ClientService,
    search_service: SearchService,
    state: ChatOrchestrationState,
) -> ChatOrchestrationState:
    """Fetch client info only. Used for 'client_info' intent."""
    user = _get_user(client_service, state)
    _fetch_client(client_service, user, state)
    return state


def assemble_full_context(
    client_service: ClientService,
    search_service: SearchService,
    state: ChatOrchestrationState,
) -> ChatOrchestrationState:
    """Fetch both client info and search results. Used for 'consult' intent."""
    user = _get_user(client_service, state)
    _fetch_client(client_service, user, state)
    _fetch_search(search_service, user, state)
    return state
