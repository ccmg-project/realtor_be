"""Client (CRM) domain DAO — clients, client_listings."""
from __future__ import annotations

from fastapi import Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.database.service import DatabaseService
from app.database.session import get_db
from app.models.client import Client, ClientListing
from app.security.tenant import scope_to_tenant


class ClientDatabaseService(DatabaseService):
    """Database operations for clients and client listings."""

    def create(self, data: dict) -> Client:
        client = Client(**data)
        self.session.add(client)
        self.flush()
        return client

    def update(self, client: Client, data: dict) -> Client:
        for key, value in data.items():
            setattr(client, key, value)
        self.flush()
        return client

    def find_by_id(self, client_id: int, tenant_id: int | None = None) -> Client | None:
        stmt = select(Client).where(Client.id == client_id)
        if tenant_id is not None:
            stmt = scope_to_tenant(stmt, Client, tenant_id)
        return self.session.scalars(stmt.limit(1)).first()

    def find_active_by_id(self, client_id: int, tenant_id: int) -> Client | None:
        stmt = select(Client).where(Client.id == client_id, Client.deleted_at.is_(None))
        stmt = scope_to_tenant(stmt, Client, tenant_id)
        return self.session.scalars(stmt.limit(1)).first()

    def list_clients(
        self,
        broker_user_id: int | None,
        tenant_id: int,
        status: str | None = None,
        keyword: str | None = None,
        phone: str | None = None,
        email: str | None = None,
        limit: int = 50,
        offset: int = 0,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> tuple[list[Client], int]:
        stmt = select(Client).where(Client.deleted_at.is_(None))
        count_stmt = select(func.count()).select_from(Client).where(Client.deleted_at.is_(None))
        if broker_user_id is not None:
            stmt = stmt.where(Client.broker_user_id == broker_user_id)
            count_stmt = count_stmt.where(Client.broker_user_id == broker_user_id)
        stmt = scope_to_tenant(stmt, Client, tenant_id)
        count_stmt = scope_to_tenant(count_stmt, Client, tenant_id)

        if status:
            stmt = stmt.where(Client.status == status)
            count_stmt = count_stmt.where(Client.status == status)
        if keyword:
            keyword_filter = f"%{keyword}%"
            clause = Client.full_name.ilike(keyword_filter)
            stmt = stmt.where(clause)
            count_stmt = count_stmt.where(clause)
        if phone:
            stmt = stmt.where(Client.phone.ilike(f"%{phone}%"))
            count_stmt = count_stmt.where(Client.phone.ilike(f"%{phone}%"))
        if email:
            stmt = stmt.where(Client.email.ilike(f"%{email}%"))
            count_stmt = count_stmt.where(Client.email.ilike(f"%{email}%"))

        total = self.session.scalar(count_stmt) or 0
        sort_column = {
            "created_at": Client.created_at,
            "updated_at": Client.updated_at,
            "full_name": Client.full_name,
        }.get(sort_by, Client.created_at)
        if sort_order.lower() == "asc":
            sort_expr = sort_column.asc()
        else:
            sort_expr = sort_column.desc()
        items = list(self.session.scalars(stmt.order_by(sort_expr).offset(offset).limit(limit)).all())
        return items, total

    def soft_delete(self, client: Client) -> Client:
        from datetime import datetime, timezone
        client.deleted_at = datetime.now(timezone.utc)
        self.flush()
        return client

    # --- Client listings (sent listings) ---

    def list_sent_listings(
        self,
        client_id: int,
        tenant_id: int,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ClientListing]:
        stmt = (
            select(ClientListing)
            .where(ClientListing.client_id == client_id)
            .order_by(ClientListing.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        stmt = scope_to_tenant(stmt, ClientListing, tenant_id)
        return list(self.session.scalars(stmt).all())

    def get_sent_listing(self, client_id: int, listing_id: int, tenant_id: int | None = None) -> ClientListing | None:
        stmt = select(ClientListing).where(
            ClientListing.client_id == client_id,
            ClientListing.listing_id == listing_id,
        )
        if tenant_id is not None:
            stmt = scope_to_tenant(stmt, ClientListing, tenant_id)
        return self.session.scalars(stmt.limit(1)).first()

    def create_sent_listing(self, data: dict) -> ClientListing:
        relation = ClientListing(**data)
        self.session.add(relation)
        self.flush()
        return relation

    def delete_sent_listing(self, relation: ClientListing) -> None:
        self.session.delete(relation)
        self.flush()

    def already_sent(self, client_id: int, listing_id: int, tenant_id: int | None = None) -> bool:
        return self.get_sent_listing(client_id=client_id, listing_id=listing_id, tenant_id=tenant_id) is not None

    def list_recent_clients_for_listing(self, listing_id: int, tenant_id: int, limit: int = 50, offset: int = 0) -> list[ClientListing]:
        stmt = select(ClientListing).where(ClientListing.listing_id == listing_id).order_by(ClientListing.created_at.desc()).offset(offset).limit(limit)
        stmt = scope_to_tenant(stmt, ClientListing, tenant_id)
        return list(self.session.scalars(stmt).all())

    def append_interaction(self, client: Client, event: dict) -> Client:
        interaction_json = client.interaction_json or {}
        events = list(interaction_json.get("events") or [])
        events.append(event)
        interaction_json["events"] = events
        interaction_json["last_interaction_at"] = event.get("created_at")
        interaction_json["last_interaction_type"] = event.get("type")
        client.interaction_json = interaction_json
        flag_modified(client, "interaction_json")
        self.flush()
        return client

    def get_interaction_events(self, client: Client) -> list[dict]:
        interaction_json = client.interaction_json or {}
        events = interaction_json.get("events") or []
        return list(events)


def build_client_db(session: Session = Depends(get_db)) -> ClientDatabaseService:
    return ClientDatabaseService(session)
