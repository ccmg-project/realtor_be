"""Client API routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies.rbac import permission_guard
from app.api.dependencies.tenant import get_tenant_context
from app.core.responses import BaseResponse
from app.models.user import User
from app.schemas.client import (
    ClientContextResponse,
    ClientCreate,
    ClientInteractionCreate,
    ClientListFilters,
    ClientListResponse,
    ClientListingLinkResponse,
    ClientResponse,
    ClientSentListingResponse,
    ClientTimelineResponse,
    ClientUpdate,
)
from app.services.client import ClientService, get_client_service

client_router = APIRouter(prefix="/clients", tags=["clients"], dependencies=[Depends(get_tenant_context)])


@client_router.get("", response_model=BaseResponse[ClientListResponse], summary="List clients")
def list_clients(
    current_user: User = Depends(permission_guard("client", "read")),
    service: ClientService = Depends(get_client_service),
    filters: ClientListFilters = Depends(),
) -> BaseResponse[ClientListResponse]:
    items, total = service.list_clients(current_user=current_user, filters=filters)
    return BaseResponse(
        data=ClientListResponse(items=[ClientResponse.model_validate(item) for item in items], total=total, limit=filters.limit, offset=filters.offset),
    )


@client_router.post("", response_model=BaseResponse[ClientResponse], summary="Create client")
def create_client(
    payload: ClientCreate,
    current_user: User = Depends(permission_guard("client", "create")),
    service: ClientService = Depends(get_client_service),
) -> BaseResponse[ClientResponse]:
    return BaseResponse(data=ClientResponse.model_validate(service.create_client(current_user, payload)))


@client_router.get("/{client_id}", response_model=BaseResponse[ClientResponse], summary="Get client detail")
def get_client(
    client_id: int,
    current_user: User = Depends(permission_guard("client", "read")),
    service: ClientService = Depends(get_client_service),
) -> BaseResponse[ClientResponse]:
    return BaseResponse(data=ClientResponse.model_validate(service.get_client(current_user, client_id)))


@client_router.get("/{client_id}/listings", response_model=BaseResponse[list[ClientSentListingResponse]], summary="List listings sent to a client")
def list_client_sent_listings(
    client_id: int,
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(permission_guard("client", "read")),
    service: ClientService = Depends(get_client_service),
) -> BaseResponse[list[ClientSentListingResponse]]:
    items = service.list_sent_listings(current_user, client_id, limit=limit, offset=offset)
    return BaseResponse(data=[ClientSentListingResponse.model_validate(item) for item in items])


@client_router.get("/{client_id}/listings/{listing_id}", response_model=BaseResponse[dict[str, bool]], summary="Check if listing was already sent to a client")
def already_sent_to_client(
    client_id: int,
    listing_id: int,
    current_user: User = Depends(permission_guard("client", "read")),
    service: ClientService = Depends(get_client_service),
) -> BaseResponse[dict[str, bool]]:
    return BaseResponse(data={"already_sent": service.already_sent(current_user, client_id, listing_id)})


@client_router.post("/{client_id}/listings/{listing_id}", response_model=BaseResponse[ClientListingLinkResponse], summary="Link listing to client")
def link_listing_to_client(
    client_id: int,
    listing_id: int,
    message: str | None = None,
    current_user: User = Depends(permission_guard("client", "update")),
    service: ClientService = Depends(get_client_service),
) -> BaseResponse[ClientListingLinkResponse]:
    relation = service.link_listing(current_user, client_id, listing_id, message=message)
    return BaseResponse(data=ClientListingLinkResponse(already_linked=True, client_listing_id=relation.id))


@client_router.delete("/{client_id}/listings/{listing_id}", response_model=BaseResponse[dict[str, bool]], summary="Unlink listing from client")
def unlink_listing_from_client(
    client_id: int,
    listing_id: int,
    current_user: User = Depends(permission_guard("client", "update")),
    service: ClientService = Depends(get_client_service),
) -> BaseResponse[dict[str, bool]]:
    service.unlink_listing(current_user, client_id, listing_id)
    return BaseResponse(data={"deleted": True})


@client_router.get("/{client_id}/context", response_model=BaseResponse[ClientContextResponse], summary="Get client context for search/chat")
def get_client_context(
    client_id: int,
    current_user: User = Depends(permission_guard("client", "read")),
    service: ClientService = Depends(get_client_service),
) -> BaseResponse[ClientContextResponse]:
    return BaseResponse(data=service.get_client_context(current_user, client_id))


@client_router.get("/{client_id}/timeline", response_model=BaseResponse[ClientTimelineResponse], summary="Get client interaction timeline")
def get_client_timeline(
    client_id: int,
    current_user: User = Depends(permission_guard("client", "read")),
    service: ClientService = Depends(get_client_service),
) -> BaseResponse[ClientTimelineResponse]:
    return BaseResponse(data=ClientTimelineResponse.model_validate(service.get_timeline(current_user, client_id)))


@client_router.post("/{client_id}/interactions", response_model=BaseResponse[ClientResponse], summary="Append client interaction")
def append_client_interaction(
    client_id: int,
    payload: ClientInteractionCreate,
    current_user: User = Depends(permission_guard("client", "update")),
    service: ClientService = Depends(get_client_service),
) -> BaseResponse[ClientResponse]:
    return BaseResponse(data=ClientResponse.model_validate(service.append_interaction(current_user, client_id, payload)))


@client_router.patch("/{client_id}", response_model=BaseResponse[ClientResponse], summary="Update client")
def update_client(
    client_id: int,
    payload: ClientUpdate,
    current_user: User = Depends(permission_guard("client", "update")),
    service: ClientService = Depends(get_client_service),
) -> BaseResponse[ClientResponse]:
    return BaseResponse(data=ClientResponse.model_validate(service.update_client(current_user, client_id, payload)))


@client_router.delete("/{client_id}", response_model=BaseResponse[ClientResponse], summary="Soft delete client")
def delete_client(
    client_id: int,
    current_user: User = Depends(permission_guard("client", "delete")),
    service: ClientService = Depends(get_client_service),
) -> BaseResponse[ClientResponse]:
    return BaseResponse(data=ClientResponse.model_validate(service.delete_client(current_user, client_id)))
