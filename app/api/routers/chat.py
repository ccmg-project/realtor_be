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


@chat_router.post("/messages", response_model=BaseResponse[ChatMessageResponse], summary="Append chat message")
def create_chat_message(
    payload: ChatMessageCreate,
    current_user: User = Depends(permission_guard("chat", "create")),
    service: ChatService = Depends(get_chat_service),
) -> BaseResponse[ChatMessageResponse]:
    return BaseResponse(data=ChatMessageResponse.model_validate(service.append_message(current_user, payload)))


@chat_router.post("/messages/ai", response_model=BaseResponse[ChatMessageResponse], summary="Run chat orchestration")
def create_chat_message_ai(
    payload: ChatMessageCreate,
    current_user: User = Depends(permission_guard("chat", "create")),
    service: ChatService = Depends(get_chat_service),
) -> BaseResponse[ChatMessageResponse]:
    result = service.orchestrate_message(current_user, payload)
    return BaseResponse(data=ChatMessageResponse.model_validate(result))
