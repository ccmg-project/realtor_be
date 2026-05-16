"""Chat API placeholders with RBAC guards."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies.rbac import permission_guard
from app.api.dependencies.tenant import get_tenant_context
from app.core.responses import BaseResponse

chat_router = APIRouter(prefix="/chat", tags=["chat"], dependencies=[Depends(get_tenant_context)])


@chat_router.get("", response_model=BaseResponse[dict[str, str]], summary="Read chat sessions")
def list_chat_sessions(current_user=Depends(permission_guard("chat", "read"))) -> BaseResponse[dict[str, str]]:
    return BaseResponse(data={"message": f"chat read granted for {current_user.email}"})


@chat_router.post("", response_model=BaseResponse[dict[str, str]], summary="Create chat message")
def create_chat_message(current_user=Depends(permission_guard("chat", "create"))) -> BaseResponse[dict[str, str]]:
    return BaseResponse(data={"message": f"chat create granted for {current_user.email}"})
