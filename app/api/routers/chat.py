"""Chat API placeholders with RBAC guards."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies.rbac import permission_guard
from app.api.dependencies.tenant import get_tenant_context

chat_router = APIRouter(prefix="/chat", tags=["chat"], dependencies=[Depends(get_tenant_context)])


@chat_router.get("", summary="Read chat sessions")
def list_chat_sessions(current_user=Depends(permission_guard("chat", "read"))) -> dict[str, str]:
    return {"message": f"chat read granted for {current_user.email}"}


@chat_router.post("", summary="Create chat message")
def create_chat_message(current_user=Depends(permission_guard("chat", "create"))) -> dict[str, str]:
    return {"message": f"chat create granted for {current_user.email}"}
