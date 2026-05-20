"""Chat orchestration entry point."""
from __future__ import annotations

from typing import TYPE_CHECKING

from app.core.config import get_settings
from app.orchestrator.context import ContextManager
from app.orchestrator.providers import BaseLLMProvider, ModelRouter
from app.orchestrator.prompts import PromptManager
from app.orchestrator.reliability import RetryConfig, RetryHandler
from app.orchestrator.graphs.chat_graph import build_chat_graph
from app.orchestrator.state.chat_state import ChatOrchestrationState
from app.services.client import ClientService
from app.services.search import SearchService

if TYPE_CHECKING:
    from app.services.chat import ChatService
    from app.models.user import User


class ChatOrchestrator:
    """Main chat agent entry point, similar to the demo LegalAgent."""

    def __init__(self, chat_service: ChatService, client_service: ClientService, search_service: SearchService) -> None:
        settings = get_settings()
        self.chat_service = chat_service
        self.client_service = client_service
        self.search_service = search_service
        self.prompt_manager = PromptManager()
        self.context_manager = ContextManager()
        self.model_router = ModelRouter()
        self.provider: BaseLLMProvider = self.model_router.get_provider()
        self.retry_handler = RetryHandler(
            RetryConfig(max_retries=settings.llm_max_retries, backoff_seconds=settings.llm_retry_backoff_seconds)
        )
        self.graph = build_chat_graph(
            session_fetcher=chat_service,
            client_context_fetcher=client_service,
            search_fetcher=search_service,
            llm=self.provider,
            checkpointer=None,
        )

    def process_message(self, session_id: int, message_text: str, current_user: User) -> ChatOrchestrationState:
        session = self.chat_service.get_session(current_user, session_id)
        state = ChatOrchestrationState(
            session_id=session.id,
            tenant_id=session.tenant_id,
            broker_user_id=session.broker_user_id,
            client_id=session.client_id,
            message_text=message_text,
        )
        response_state = self.retry_handler.run(lambda: self.graph.invoke(state))
        if isinstance(response_state, dict):
            return ChatOrchestrationState(
                session_id=response_state.get("session_id", state.session_id),
                tenant_id=response_state.get("tenant_id", state.tenant_id),
                broker_user_id=response_state.get("broker_user_id", state.broker_user_id),
                client_id=response_state.get("client_id", state.client_id),
                message_text=response_state.get("message_text", state.message_text),
                history=response_state.get("history", state.history),
                retrieved_context=response_state.get("retrieved_context", state.retrieved_context),
                response_text=response_state.get("response_text", state.response_text),
                trace_meta=response_state.get("trace_meta", state.trace_meta),
                session_context=response_state.get("session_context", state.session_context),
                client_context=response_state.get("client_context", state.client_context),
                search_context=response_state.get("search_context", state.search_context),
            )
        return response_state
