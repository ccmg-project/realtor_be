"""Client API placeholders with RBAC guards."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies.rbac import permission_guard
from app.api.dependencies.tenant import get_tenant_context

client_router = APIRouter(prefix="/clients", tags=["clients"], dependencies=[Depends(get_tenant_context)])


@client_router.get("", summary="List clients")
def list_clients(current_user=Depends(permission_guard("client", "read"))) -> dict[str, str]:
    return {"message": f"client read granted for {current_user.email}"}


@client_router.post("", summary="Create client")
def create_client(current_user=Depends(permission_guard("client", "create"))) -> dict[str, str]:
    return {"message": f"client create granted for {current_user.email}"}


@client_router.patch("/{client_id}", summary="Update client")
def update_client(client_id: int, current_user=Depends(permission_guard("client", "update"))) -> dict[str, str]:
    return {"message": f"client {client_id} update granted for {current_user.email}"}


@client_router.delete("/{client_id}", summary="Delete client")
def delete_client(client_id: int, current_user=Depends(permission_guard("client", "delete"))) -> dict[str, str]:
    return {"message": f"client {client_id} delete granted for {current_user.email}"}
