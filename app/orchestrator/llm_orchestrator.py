"""Chat orchestration entry point."""
from __future__ import annotations

import time
from typing import TYPE_CHECKING

from app.core.config import get_settings
from app.core.logger import logger
from app.orchestrator.context_manager import ContextManager
from app.orchestrator.providers import BaseLLMProvider, ModelRouter
from app.orchestrator.prompt_manager import PromptManager
from app.orchestrator.retry_handler import RetryConfig, RetryHandler
from app.orchestrator.chat_graph import build_chat_graph
from app.orchestrator.chat_state import ChatOrchestrationState
from app.services.client import ClientService
from app.services.search import SearchService

if TYPE_CHECKING:
    from app.services.chat import ChatService
    from app.models.user import User


class ChatOrchestrator:
    """Main chat agent entry point."""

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

    def process_message(self, session_id: int, message_text: str, current_user: User, user_message_id: int | None = None) -> ChatOrchestrationState:
        t0 = time.perf_counter()
        logger.info("[ChatOrchestrator] --- Start processing message for session %s ---", session_id)
        session = self.chat_service.get_session(current_user, session_id)
        state = ChatOrchestrationState(
            session_id=session.id,
            tenant_id=session.tenant_id,
            broker_user_id=session.broker_user_id,
            client_id=session.client_id,
            message_text=message_text,
            user_message_id=user_message_id,
        )
        response_state = self.retry_handler.run(lambda: self.graph.invoke(state))
        if isinstance(response_state, dict):
            defaults = {f.name: getattr(state, f.name) for f in state.__dataclass_fields__.values()}
            defaults.update(response_state)
            response_state = ChatOrchestrationState(**defaults)
        
        logger.info(
            "[ChatOrchestrator] --- Finished processing message for session %s in %.3fs. Response snippet: '%s' ---",
            session_id,
            time.perf_counter() - t0,
            (response_state.response_text or "")[:80].replace('\n', ' ')
        )
        return response_state
