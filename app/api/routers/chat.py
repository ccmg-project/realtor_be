"""Chat API routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.dependencies.rbac import permission_guard
from app.api.dependencies.tenant import get_tenant_context
from app.core.responses import BaseResponse
from app.models.user import User
from app.schemas.chat import (
    ChatMessageCreate,
    ChatMessageListResponse,
    ChatMessageResponse,
    ChatSessionCreate,
    ChatSessionListResponse,
    ChatSessionResponse,
    ChatSessionUpdate,
)
from app.services.chat import ChatService, get_chat_service

chat_router = APIRouter(prefix="/chat", tags=["chat"], dependencies=[Depends(get_tenant_context)])


@chat_router.get("/sessions", response_model=BaseResponse[ChatSessionListResponse], summary="List chat sessions")
def list_chat_sessions(
    current_user: User = Depends(permission_guard("chat", "read")),
    service: ChatService = Depends(get_chat_service),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> BaseResponse[ChatSessionListResponse]:
    items, total = service.list_sessions(current_user=current_user, limit=limit, offset=offset)
    return BaseResponse(
        data=ChatSessionListResponse(
            items=[ChatSessionResponse.model_validate(item) for item in items],
            total=total,
            limit=limit,
            offset=offset,
        ),
    )


@chat_router.post("/sessions", response_model=BaseResponse[ChatSessionResponse], summary="Create chat session")
def create_chat_session(
    payload: ChatSessionCreate,
    current_user: User = Depends(permission_guard("chat", "create")),
    service: ChatService = Depends(get_chat_service),
) -> BaseResponse[ChatSessionResponse]:
    return BaseResponse(data=ChatSessionResponse.model_validate(service.create_session(current_user, payload)))


@chat_router.get("/sessions/{session_id}", response_model=BaseResponse[ChatSessionResponse], summary="Get chat session detail")
def get_chat_session(
    session_id: int,
    current_user: User = Depends(permission_guard("chat", "read")),
    service: ChatService = Depends(get_chat_service),
) -> BaseResponse[ChatSessionResponse]:
    return BaseResponse(data=ChatSessionResponse.model_validate(service.get_session(current_user, session_id)))


@chat_router.get("/sessions/{session_id}/messages", response_model=BaseResponse[ChatMessageListResponse], summary="List chat messages")
def list_chat_messages(
    session_id: int,
    current_user: User = Depends(permission_guard("chat", "read")),
    service: ChatService = Depends(get_chat_service),
    limit: int = Query(default=20, ge=1, le=100),
) -> BaseResponse[ChatMessageListResponse]:
    items = service.list_messages(current_user=current_user, session_id=session_id, limit=limit)
    return BaseResponse(
        data=ChatMessageListResponse(
            items=[ChatMessageResponse.model_validate(item) for item in items],
            total=len(items),
        ),
    )



@chat_router.post(
    "/messages/ai",
    summary="Run chat orchestration",
    responses={200: {"model": BaseResponse[ChatMessageResponse]}}
)
async def create_chat_message_ai(
    payload: ChatMessageCreate,
    current_user: User = Depends(permission_guard("chat", "create")),
    service: ChatService = Depends(get_chat_service),
):
    if payload.stream:
        from fastapi.responses import StreamingResponse
        return StreamingResponse(
            service.orchestrate_message_stream(current_user, payload),
            media_type="text/event-stream",
            headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache"},
        )
        
    import anyio
    result = await anyio.to_thread.run_sync(service.orchestrate_message, current_user, payload)
    return BaseResponse(data=ChatMessageResponse.model_validate(result))


@chat_router.get("/sessions/{session_id}/memories", response_model=BaseResponse[dict | None], summary="Get session memories")
def get_session_memories(
    session_id: int,
    current_user: User = Depends(permission_guard("chat", "read")),
    service: ChatService = Depends(get_chat_service),
) -> BaseResponse[dict | None]:
    session = service.get_session(current_user, session_id)
    if not session.aggregated_memory:
        session = service.initialize_aggregated_memory(current_user, session_id)
    return BaseResponse(data=session.aggregated_memory)


@chat_router.post("/sessions/{session_id}/summarize", response_model=BaseResponse[ChatSessionResponse], summary="Manually trigger rolling summary")
def manual_summarize_session(
    session_id: int,
    current_user: User = Depends(permission_guard("chat", "update")),
    service: ChatService = Depends(get_chat_service),
) -> BaseResponse[ChatSessionResponse]:
    session = service.manual_summarize(current_user, session_id)
    return BaseResponse(data=ChatSessionResponse.model_validate(session))


@chat_router.post("/sessions/{session_id}/initialize-memory", response_model=BaseResponse[ChatSessionResponse], summary="Manually trigger aggregated memory compilation")
def initialize_aggregated_memory(
    session_id: int,
    current_user: User = Depends(permission_guard("chat", "update")),
    service: ChatService = Depends(get_chat_service),
) -> BaseResponse[ChatSessionResponse]:
    session = service.initialize_aggregated_memory(current_user, session_id)
    return BaseResponse(data=ChatSessionResponse.model_validate(session))


@chat_router.delete("/memories/{memory_id}", response_model=BaseResponse[bool], summary="Delete a memory")
def delete_memory(
    memory_id: str,
    current_user: User = Depends(permission_guard("chat", "delete")),
    service: ChatService = Depends(get_chat_service),
) -> BaseResponse[bool]:
    service.delete_memory(current_user, memory_id)
    return BaseResponse(data=True)


@chat_router.post("/sessions/{session_id}/reset-memory", response_model=BaseResponse[ChatSessionResponse], summary="Reset session memory")
def reset_session_memory(
    session_id: int,
    current_user: User = Depends(permission_guard("chat", "update")),
    service: ChatService = Depends(get_chat_service),
) -> BaseResponse[ChatSessionResponse]:
    session = service.reset_memory(current_user, session_id)
    return BaseResponse(data=ChatSessionResponse.model_validate(session))


@chat_router.patch("/sessions/{session_id}", response_model=BaseResponse[ChatSessionResponse], summary="Update chat session")
def update_chat_session(
    session_id: int,
    payload: ChatSessionUpdate,
    current_user: User = Depends(permission_guard("chat", "update")),
    service: ChatService = Depends(get_chat_service),
) -> BaseResponse[ChatSessionResponse]:
    session = service.update_session(current_user, session_id, payload)
    return BaseResponse(data=ChatSessionResponse.model_validate(session))


@chat_router.delete("/sessions/{session_id}", response_model=BaseResponse[bool], summary="Delete chat session")
def delete_chat_session(
    session_id: int,
    current_user: User = Depends(permission_guard("chat", "delete")),
    service: ChatService = Depends(get_chat_service),
) -> BaseResponse[bool]:
    service.delete_session(current_user, session_id)
    return BaseResponse(data=True)
