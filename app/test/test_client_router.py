from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import app
from app.models.user import User
from app.schemas.client import ClientCreate, ClientListFilters, ClientStatusUpdate, ClientUpdate
from app.security.exceptions import ClientForbiddenError, ClientNotFoundError, ClientValidationError, PermissionDeniedError


class FakeClient:
    def __init__(self, **kwargs):
        now = datetime.now(timezone.utc)
        defaults = {
            "id": 1,
            "tenant_id": 1,
            "broker_user_id": 1,
            "full_name": "Nguyen Van A",
            "phone": "0900000000",
            "email": "a@example.com",
            "customer_type": "buyer",
            "goal_type": "buy",
            "budget_min": 1000,
            "budget_max": 2000,
            "status": "new",
            "summary": "Test client",
            "preference_json": {},
            "interaction_json": {},
            "created_at": now,
            "updated_at": now,
            "deleted_at": None,
        }
        defaults.update(kwargs)
        self.__dict__.update(defaults)


class FakeClientListing:
    def __init__(self, **kwargs):
        now = datetime.now(timezone.utc)
        defaults = {
            "id": 1,
            "tenant_id": 1,
            "client_id": 1,
            "listing_id": 10,
            "broker_user_id": 1,
            "message": "Sent listing",
            "status": "sent",
            "created_at": now,
        }
        defaults.update(kwargs)
        self.__dict__.update(defaults)


class FakeClientService:
    def __init__(self):
        self.calls: list[tuple[str, tuple, dict]] = []
        self.list_result = ([FakeClient(id=11), FakeClient(id=12, full_name="Nguyen Van B")], 2)
        self.created = FakeClient(id=99)
        self.sent_listings = [FakeClientListing(id=21), FakeClientListing(id=22, listing_id=11)]

    def list_clients(self, current_user: User, filters: ClientListFilters):
        self.calls.append(("list", (current_user, filters), {}))
        return self.list_result

    def create_client(self, current_user: User, payload: ClientCreate):
        self.calls.append(("create", (current_user, payload), {}))
        return self.created

    def get_client(self, current_user: User, client_id: int):
        self.calls.append(("get", (current_user, client_id), {}))
        return FakeClient(id=client_id)

    def update_client(self, current_user: User, client_id: int, payload: ClientUpdate):
        self.calls.append(("update", (current_user, client_id, payload), {}))
        return FakeClient(id=client_id, full_name=payload.full_name or "Nguyen Van A")

    def update_client_status(self, current_user: User, client_id: int, payload: ClientStatusUpdate):
        self.calls.append(("status", (current_user, client_id, payload), {}))
        return FakeClient(id=client_id, status=payload.status)

    def delete_client(self, current_user: User, client_id: int):
        self.calls.append(("delete", (current_user, client_id), {}))
        return FakeClient(id=client_id, status="archived", deleted_at=datetime.now(timezone.utc))

    def list_sent_listings(self, current_user: User, client_id: int, limit: int = 50, offset: int = 0):
        self.calls.append(("sent-listings", (current_user, client_id), {"limit": limit, "offset": offset}))
        return self.sent_listings

    def already_sent(self, current_user: User, client_id: int, listing_id: int):
        self.calls.append(("already-sent", (current_user, client_id, listing_id), {}))
        return True


class ExceptionRaisingClientService(FakeClientService):
    def __init__(self, exc: Exception):
        super().__init__()
        self.exc = exc

    def list_clients(self, current_user: User, filters: ClientListFilters):
        raise self.exc

    def create_client(self, current_user: User, payload: ClientCreate):
        raise self.exc

    def get_client(self, current_user: User, client_id: int):
        raise self.exc

    def update_client(self, current_user: User, client_id: int, payload: ClientUpdate):
        raise self.exc

    def update_client_status(self, current_user: User, client_id: int, payload: ClientStatusUpdate):
        raise self.exc

    def delete_client(self, current_user: User, client_id: int):
        raise self.exc

    def list_sent_listings(self, current_user: User, client_id: int, limit: int = 50, offset: int = 0):
        raise self.exc


class RealClientService(FakeClientService):
    def __init__(self):
        super().__init__()
        from app.services.client import ClientService

        self.real = ClientService(self._db(), self._audit_db())

    def _db(self):
        mock = MagicMock()
        mock.find_active_by_id.side_effect = lambda client_id, tenant_id: FakeClient(id=client_id, tenant_id=tenant_id)
        mock.list_by_broker.return_value = ([FakeClient(id=11), FakeClient(id=12)], 2)
        mock.create.side_effect = lambda data: FakeClient(**data, id=99)
        mock.update.side_effect = lambda client, data: FakeClient(**{**client.__dict__, **data})
        mock.soft_delete.side_effect = lambda client: FakeClient(**{**client.__dict__, "status": "archived", "deleted_at": datetime.now(timezone.utc)})
        mock.list_sent_listings.return_value = [FakeClientListing(id=21), FakeClientListing(id=22)]
        mock.already_sent.return_value = True
        mock.commit = MagicMock()
        mock.refresh = MagicMock(side_effect=lambda obj: obj)
        return mock

    def _audit_db(self):
        mock = MagicMock()
        mock.log_action.return_value = None
        return mock

    def list_clients(self, current_user: User, filters: ClientListFilters):
        return self.real.list_clients(current_user, filters)

    def create_client(self, current_user: User, payload: ClientCreate):
        return self.real.create_client(current_user, payload)

    def get_client(self, current_user: User, client_id: int):
        return self.real.get_client(current_user, client_id)

    def update_client(self, current_user: User, client_id: int, payload: ClientUpdate):
        return self.real.update_client(current_user, client_id, payload)

    def update_client_status(self, current_user: User, client_id: int, payload: ClientStatusUpdate):
        return self.real.update_client_status(current_user, client_id, payload)

    def delete_client(self, current_user: User, client_id: int):
        return self.real.delete_client(current_user, client_id)

    def list_sent_listings(self, current_user: User, client_id: int, limit: int = 50, offset: int = 0):
        return self.real.list_sent_listings(current_user, client_id, limit, offset)


def make_user(*, tenant_id: int | None = 1, role_code: str = "TENANT_ADMIN", user_id: int = 1) -> SimpleNamespace:
    return SimpleNamespace(
        id=user_id,
        tenant_id=tenant_id,
        email="broker@realtor.ai",
        phone=None,
        full_name="Broker",
        password_hash="x",
        status="active",
        role_id=1,
        broker_settings={},
        role=SimpleNamespace(code=role_code),
    )


def client_with_overrides(*, user: SimpleNamespace | None = None, service: FakeClientService | None = None) -> TestClient:
    test_app: FastAPI = app
    test_app.dependency_overrides.clear()
    from app.api.dependencies.auth import get_current_user
    from app.api.dependencies.rbac import build_permission_db
    from app.api.dependencies.tenant import get_tenant_context
    from app.services.client import get_client_service

    if user is None:
        user = make_user()
    if service is None:
        service = FakeClientService()

    async def override_tenant_context():
        if user.tenant_id is None and user.role.code != "SUPER_ADMIN":
            raise PermissionDeniedError("Missing tenant context")
        return SimpleNamespace(tenant_id=user.tenant_id)

    async def override_get_current_user():
        return user

    def override_build_permission_db():
        mock_db = MagicMock()
        mock_db.list_for_role.return_value = []
        return mock_db

    test_app.dependency_overrides[get_tenant_context] = override_tenant_context
    test_app.dependency_overrides[get_current_user] = override_get_current_user
    test_app.dependency_overrides[build_permission_db] = override_build_permission_db
    test_app.dependency_overrides[get_client_service] = lambda: service

    return TestClient(test_app)


def teardown_function():
    app.dependency_overrides.clear()


def test_list_clients_success():
    service = FakeClientService()
    client = client_with_overrides(service=service)

    response = client.get("/api/v1/clients?limit=10&offset=0&status=new&keyword=Nguyen&phone=0900&email=a@example.com")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    data = body["data"]
    assert data["total"] == 2
    assert data["limit"] == 10
    assert data["offset"] == 0
    assert len(data["items"]) == 2
    assert service.calls[0][0] == "list"
    assert service.calls[0][1][1].status == "new"
    assert service.calls[0][1][1].keyword == "Nguyen"
    assert service.calls[0][1][1].phone == "0900"
    assert service.calls[0][1][1].email == "a@example.com"


def test_create_client_success():
    service = FakeClientService()
    client = client_with_overrides(service=service)

    payload = {
        "full_name": "Nguyen Van A",
        "phone": "0900000000",
        "email": "a@example.com",
        "customer_type": "buyer",
        "goal_type": "buy",
        "budget_min": 1000,
        "budget_max": 2000,
        "status": "new",
        "summary": "New lead",
        "preference_json": {"district": "Thu Duc"},
        "interaction_json": {"note": "called once"},
    }
    response = client.post("/api/v1/clients", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["id"] == 99
    assert body["data"]["full_name"] == "Nguyen Van A"
    assert service.calls[0][0] == "create"


def test_get_client_success():
    client = client_with_overrides()

    response = client.get("/api/v1/clients/123")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["id"] == 123


def test_update_client_success():
    service = FakeClientService()
    client = client_with_overrides(service=service)

    response = client.patch("/api/v1/clients/123", json={"full_name": "Updated Name", "status": "contacted"})

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["id"] == 123
    assert body["data"]["full_name"] == "Updated Name"
    assert service.calls[0][0] == "update"


def test_update_client_status_success():
    service = FakeClientService()
    client = client_with_overrides(service=service)

    response = client.patch("/api/v1/clients/123/status", json={"status": "qualified"})

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["status"] == "qualified"
    assert service.calls[0][0] == "status"


def test_delete_client_success():
    service = FakeClientService()
    client = client_with_overrides(service=service)

    response = client.delete("/api/v1/clients/123")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["id"] == 123
    assert body["data"]["status"] == "archived"
    assert service.calls[0][0] == "delete"


def test_list_sent_listings_success():
    service = FakeClientService()
    client = client_with_overrides(service=service)

    response = client.get("/api/v1/clients/123/listings?limit=5&offset=1")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert len(body["data"]) == 2
    assert service.calls[0][0] == "sent-listings"
    assert service.calls[0][2]["limit"] == 5
    assert service.calls[0][2]["offset"] == 1


def test_already_sent_success():
    service = FakeClientService()
    client = client_with_overrides(service=service)

    response = client.get("/api/v1/clients/123/listings/10")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["already_sent"] is True
    assert service.calls[0][0] == "already-sent"


def test_create_client_rejects_invalid_status_from_schema():
    client = client_with_overrides()
    response = client.post(
        "/api/v1/clients",
        json={
            "full_name": "Nguyen Van A",
            "phone": "0900000000",
            "email": "a@example.com",
            "customer_type": "buyer",
            "goal_type": "buy",
            "budget_min": 1000,
            "budget_max": 2000,
            "status": "paused",
            "summary": "New lead",
            "preference_json": {},
            "interaction_json": {},
        },
    )

    assert response.status_code == 422


def test_update_client_status_rejects_invalid_status_from_schema():
    client = client_with_overrides()

    response = client.patch("/api/v1/clients/123/status", json={"status": "paused"})

    assert response.status_code == 422


def test_list_clients_rejects_negative_offset():
    client = client_with_overrides()

    response = client.get("/api/v1/clients?offset=-1")

    assert response.status_code == 422


def test_client_validation_error_is_bubbled_from_service():
    client = client_with_overrides(service=ExceptionRaisingClientService(ClientValidationError("Invalid client status: paused")))

    response = client.patch("/api/v1/clients/123/status", json={"status": "qualified"})

    assert response.status_code == 422
    body = response.json()
    assert body["success"] is False
    assert "Invalid client status" in body["message"]


def test_client_not_found_is_bubbled_from_service():
    client = client_with_overrides(service=ExceptionRaisingClientService(ClientNotFoundError()))

    response = client.get("/api/v1/clients/999")

    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["message"] == "Client not found"


def test_client_forbidden_is_bubbled_from_service():
    client = client_with_overrides(service=ExceptionRaisingClientService(ClientForbiddenError()))

    response = client.delete("/api/v1/clients/123")

    assert response.status_code == 403
    body = response.json()
    assert body["success"] is False
    assert body["message"] == "You do not have permission to modify this client"


def test_tenant_scope_missing_is_rejected():
    client = client_with_overrides(user=make_user(tenant_id=None))

    response = client.post(
        "/api/v1/clients",
        json={
            "full_name": "Nguyen Van A",
            "phone": "0900000000",
            "email": "a@example.com",
            "customer_type": "buyer",
            "goal_type": "buy",
            "budget_min": 1000,
            "budget_max": 2000,
            "status": "new",
            "summary": "New lead",
            "preference_json": {},
            "interaction_json": {},
        },
    )

    assert response.status_code == 403
    body = response.json()
    assert body["success"] is False
    assert body["message"] == "Missing tenant context"


def test_role_without_permission_is_rejected_by_guard():
    user = make_user(role_code="BROKER")
    client = client_with_overrides(user=user)

    response = client.delete("/api/v1/clients/123")

    assert response.status_code == 403
    body = response.json()
    assert body["success"] is False
    assert "Missing permission" in body["message"]


def test_super_admin_can_pass_tenant_override():
    client = client_with_overrides(user=make_user(tenant_id=None, role_code="SUPER_ADMIN"))

    response = client.get("/api/v1/clients/123")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["id"] == 123
