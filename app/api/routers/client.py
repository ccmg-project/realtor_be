"""Client API placeholders with RBAC guards."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies.rbac import permission_guard
from app.api.dependencies.tenant import get_tenant_context
from app.core.responses import BaseResponse

client_router = APIRouter(prefix="/clients", tags=["clients"], dependencies=[Depends(get_tenant_context)])


@client_router.get("", response_model=BaseResponse[dict[str, str]], summary="List clients")
def list_clients(current_user=Depends(permission_guard("client", "read"))) -> BaseResponse[dict[str, str]]:
    return BaseResponse(data={"message": f"client read granted for {current_user.email}"})


@client_router.post("", response_model=BaseResponse[dict[str, str]], summary="Create client")
def create_client(current_user=Depends(permission_guard("client", "create"))) -> BaseResponse[dict[str, str]]:
    return BaseResponse(data={"message": f"client create granted for {current_user.email}"})


@client_router.patch("/{client_id}", response_model=BaseResponse[dict[str, str]], summary="Update client")
def update_client(client_id: int, current_user=Depends(permission_guard("client", "update"))) -> BaseResponse[dict[str, str]]:
    return BaseResponse(data={"message": f"client {client_id} update granted for {current_user.email}"})


@client_router.delete("/{client_id}", response_model=BaseResponse[dict[str, str]], summary="Delete client")
def delete_client(client_id: int, current_user=Depends(permission_guard("client", "delete"))) -> BaseResponse[dict[str, str]]:
    return BaseResponse(data={"message": f"client {client_id} delete granted for {current_user.email}"})
