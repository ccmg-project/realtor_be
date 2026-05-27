"""Client (CRM) business logic service."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import Depends

from app.core.logger import logger

from app.models.client import Client, ClientListing
from app.models.user import User
from app.repositories.audit_repository import AuditDatabaseService, build_audit_db
from app.repositories.client_repository import ClientDatabaseService, build_client_db
from app.schemas.client import (
    ClientContextResponse,
    ClientCreate,
    ClientInteractionCreate,
    ClientListFilters,
    ClientSentListingResponse,
    ClientUpdate,
)
from app.security.exceptions import ClientForbiddenError, ClientNotFoundError, ClientValidationError, ListingNotFoundError


class ClientService:
    """Service layer for client domain logic."""

    ALLOWED_STATUSES = {"new", "qualified", "contacted", "closed", "archived"}

    def __init__(self, db: ClientDatabaseService, audit_db: AuditDatabaseService | None = None):
        self.db = db
        self.audit_db = audit_db

    def create_client(self, current_user: User, data: ClientCreate) -> Client:
        self._ensure_tenant_scope(current_user)
        self._validate_status(data.status)
        logger.info("[ClientService] Creating client '%s' in tenant %s", data.full_name, current_user.tenant_id)

        create_data = data.model_dump()
        create_data["tenant_id"] = current_user.tenant_id
        create_data["broker_user_id"] = current_user.id
        client = self.db.create(create_data)
        self._write_audit(
            current_user=current_user,
            action="client.created",
            resource_id=client.id,
            before=None,
            after=client,
        )
        self.db.commit()
        self.db.refresh(client)
        logger.info("[ClientService] Created client id %s for broker %s", client.id, current_user.id)
        return client

    def get_client(self, current_user: User, client_id: int) -> Client:
        client = self.db.find_active_by_id(client_id, current_user.tenant_id)
        if not client:
            raise ClientNotFoundError(client_id)
        return client

    def list_clients(self, current_user: User, filters: ClientListFilters) -> tuple[list[Client], int]:
        self._ensure_tenant_scope(current_user)
        self._validate_status(filters.status, allow_none=True)

        role_code = current_user.role.code if current_user.role else None
        broker_user_id = None if role_code in ("TENANT_ADMIN", "SUPER_ADMIN") else current_user.id
        return self.db.list_clients(
            broker_user_id=broker_user_id,
            tenant_id=current_user.tenant_id,
            status=filters.status,
            keyword=filters.keyword,
            phone=filters.phone,
            email=filters.email,
            limit=filters.limit,
            offset=filters.offset,
            sort_by=filters.sort_by,
            sort_order=filters.sort_order,
        )

    def update_client(self, current_user: User, client_id: int, data: ClientUpdate) -> Client:
        logger.info("[ClientService] Updating client id %s in tenant %s", client_id, current_user.tenant_id)
        client = self.get_client(current_user, client_id)
        self._enforce_ownership(current_user, client)

        update_data = data.model_dump(exclude_unset=True)
        if "status" in update_data:
            self._validate_status(update_data["status"])
        if not update_data:
            logger.info("[ClientService] No update fields specified for client id %s", client_id)
            return client

        before = self._snapshot_client(client)
        updated_client = self.db.update(client, update_data)
        self._write_audit(
            current_user=current_user,
            action="client.updated",
            resource_id=updated_client.id,
            before=before,
            after=updated_client,
        )
        self.db.commit()
        self.db.refresh(updated_client)
        logger.info("[ClientService] Successfully updated client id %s", client_id)
        return updated_client

    def delete_client(self, current_user: User, client_id: int) -> Client:
        logger.info("[ClientService] Deleting client id %s in tenant %s", client_id, current_user.tenant_id)
        client = self.get_client(current_user, client_id)
        self._enforce_ownership(current_user, client)
        before = self._snapshot_client(client)
        deleted_client = self.db.soft_delete(client)
        self._write_audit(
            current_user=current_user,
            action="client.deleted",
            resource_id=deleted_client.id,
            before=before,
            after=deleted_client,
        )
        self.db.commit()
        self.db.refresh(deleted_client)
        logger.info("[ClientService] Successfully deleted client id %s", client_id)
        return deleted_client

    def list_sent_listings(self, current_user: User, client_id: int, limit: int = 50, offset: int = 0) -> list[ClientListing]:
        client = self.get_client(current_user, client_id)
        self._enforce_ownership(current_user, client)
        return self.db.list_sent_listings(client_id=client.id, tenant_id=current_user.tenant_id, limit=limit, offset=offset)

    def already_sent(self, current_user: User, client_id: int, listing_id: int) -> bool:
        client = self.get_client(current_user, client_id)
        self._enforce_ownership(current_user, client)
        return self.db.already_sent(client_id=client.id, listing_id=listing_id, tenant_id=current_user.tenant_id)

    def link_listing(self, current_user: User, client_id: int, listing_id: int, message: str | None = None) -> ClientListing:
        from app.repositories.listing_repository import build_listing_db

        logger.info("[ClientService] Linking client id %s with listing id %s", client_id, listing_id)
        client = self.get_client(current_user, client_id)
        self._enforce_ownership(current_user, client)

        listing_db = build_listing_db(self.db.session)
        listing = listing_db.find_active_by_id(listing_id, current_user.tenant_id)
        if not listing:
            logger.warning("[ClientService] Listing id %s not found in tenant %s", listing_id, current_user.tenant_id)
            raise ListingNotFoundError(listing_id)

        existing = self.db.get_sent_listing(client_id=client.id, listing_id=listing_id, tenant_id=current_user.tenant_id)
        if existing:
            logger.info("[ClientService] Relationship already exists between client id %s and listing id %s", client_id, listing_id)
            return existing

        relation = self.db.create_sent_listing(
            {
                "tenant_id": current_user.tenant_id,
                "client_id": client.id,
                "listing_id": listing.id,
                "broker_user_id": current_user.id,
                "message": message,
                "status": "sent",
            }
        )
        self.db.commit()
        self.db.refresh(relation)
        logger.info("[ClientService] Successfully linked client id %s with listing id %s", client_id, listing_id)
        return relation

    def unlink_listing(self, current_user: User, client_id: int, listing_id: int) -> None:
        client = self.get_client(current_user, client_id)
        self._enforce_ownership(current_user, client)
        relation = self.db.get_sent_listing(client_id=client.id, listing_id=listing_id, tenant_id=current_user.tenant_id)
        if not relation:
            raise ClientNotFoundError(listing_id)
        self.db.delete_sent_listing(relation)
        self.db.commit()

    def get_client_context(self, current_user: User, client_id: int, recent_limit: int = 5) -> ClientContextResponse:
        client = self.get_client(current_user, client_id)
        self._enforce_ownership(current_user, client)
        recent_listings = self.db.list_sent_listings(client_id=client.id, tenant_id=current_user.tenant_id, limit=recent_limit, offset=0)
        
        # Build budget string
        budget_str = "N/A"
        if client.budget_min is not None or client.budget_max is not None:
            if client.budget_min is not None and client.budget_max is not None:
                budget_str = f"{client.budget_min:,.0f} - {client.budget_max:,.0f}"
            elif client.budget_min is not None:
                budget_str = f"Từ {client.budget_min:,.0f}"
            else:
                budget_str = f"Đến {client.budget_max:,.0f}"

        # Extract preferred_location & notes from preference_json
        pref = client.preference_json or {}
        preferred_location = pref.get("preferred_location") or pref.get("districts") or pref.get("location")
        if isinstance(preferred_location, list):
            preferred_location = ", ".join(map(str, preferred_location))
        elif not preferred_location:
            preferred_location = "N/A"

        notes = pref.get("notes") or pref.get("description") or client.summary or "N/A"

        return ClientContextResponse(
            id=client.id,
            name=client.full_name,
            phone=client.phone,
            email=client.email,
            customer_type=client.customer_type,
            goal_type=client.goal_type,
            budget_min=float(client.budget_min) if client.budget_min is not None else None,
            budget_max=float(client.budget_max) if client.budget_max is not None else None,
            budget=budget_str,
            preferred_location=str(preferred_location),
            notes=str(notes),
            summary=client.summary,
            preference_json=client.preference_json or {},
            interaction_json=client.interaction_json or {},
            recent_listings=[ClientSentListingResponse.model_validate(item) for item in recent_listings],
        )

    def append_interaction(self, current_user: User, client_id: int, data: ClientInteractionCreate) -> Client:
        logger.info("[ClientService] Appending interaction type '%s' to client id %s", data.type, client_id)
        client = self.get_client(current_user, client_id)
        self._enforce_ownership(current_user, client)

        event = {
            "type": data.type,
            "content": data.content,
            "actor_user_id": current_user.id,
            "tenant_id": current_user.tenant_id,
            "client_id": client.id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "metadata": data.metadata,
        }
        before = self._snapshot_client(client)
        updated_client = self.db.append_interaction(client, event)
        self._write_audit(
            current_user=current_user,
            action="client.interaction_appended",
            resource_id=updated_client.id,
            before=before,
            after=updated_client,
        )
        self.db.commit()
        self.db.refresh(updated_client)
        logger.info("[ClientService] Successfully appended interaction to client id %s", client_id)
        return updated_client

    def get_timeline(self, current_user: User, client_id: int) -> dict[str, Any]:
        client = self.get_client(current_user, client_id)
        self._enforce_ownership(current_user, client)
        events = self.db.get_interaction_events(client)
        return {"events": events, "total": len(events)}

    def _write_audit(
        self,
        current_user: User,
        action: str,
        resource_id: int | None,
        before: Client | dict | None,
        after: Client | dict | None,
    ) -> None:
        if self.audit_db is None:
            return

        try:
            self.audit_db.log_action(
                action=action,
                resource_type="client",
                resource_id=resource_id,
                tenant_id=current_user.tenant_id,
                actor_user_id=current_user.id,
                before=self._snapshot_payload(before),
                after=self._snapshot_payload(after),
            )
        except Exception:  # noqa: BLE001
            pass

    def _snapshot_payload(self, value: Client | dict | None) -> dict[str, Any]:
        if value is None:
            return {}
        if isinstance(value, dict):
            return value
        return self._snapshot_client(value)

    def _snapshot_client(self, client: Client) -> dict[str, Any]:
        return {
            "id": client.id,
            "tenant_id": client.tenant_id,
            "broker_user_id": client.broker_user_id,
            "full_name": client.full_name,
            "phone": client.phone,
            "email": client.email,
            "customer_type": client.customer_type,
            "goal_type": client.goal_type,
            "budget_min": float(client.budget_min) if client.budget_min is not None else None,
            "budget_max": float(client.budget_max) if client.budget_max is not None else None,
            "status": client.status,
            "summary": client.summary,
            "preference_json": client.preference_json or {},
            "interaction_json": client.interaction_json or {},
            "deleted_at": client.deleted_at.isoformat() if client.deleted_at else None,
            "created_at": client.created_at.isoformat() if client.created_at else None,
            "updated_at": client.updated_at.isoformat() if client.updated_at else None,
        }

    def _ensure_tenant_scope(self, user: User) -> None:
        if user.tenant_id is None:
            raise ClientForbiddenError("Tenant scope required")

    def _validate_status(self, status: str | None, allow_none: bool = False) -> None:
        if status is None and allow_none:
            return
        if status not in self.ALLOWED_STATUSES:
            raise ClientValidationError(f"Invalid client status: {status}")

    def _enforce_ownership(self, user: User, client: Client) -> None:
        if user.role and user.role.code in ("TENANT_ADMIN", "SUPER_ADMIN"):
            return
        if client.broker_user_id != user.id:
            raise ClientForbiddenError()


def get_client_service(
    db: ClientDatabaseService = Depends(build_client_db),
    audit_db: AuditDatabaseService = Depends(build_audit_db),
) -> ClientService:
    return ClientService(db, audit_db)
