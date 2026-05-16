from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import app
from app.models.user import User
from app.schemas.listing import ListingCreate, ListingListFilters, ListingListResponse, ListingResponse, ListingStatusUpdate, ListingUpdate
from app.security.exceptions import AuthenticationError, ListingForbiddenError, ListingNotFoundError, ListingValidationError, PermissionDeniedError


class FakeListing:
    def __init__(self, **kwargs):
        now = datetime.now(timezone.utc)
        defaults = {
            "id": 1,
            "tenant_id": 1,
            "created_by": 1,
            "updated_by": 1,
            "owner_user_id": 1,
            "title": "Listing A",
            "description": "Test listing",
            "price": 3000000000,
            "area": 72,
            "listing_type": "sale",
            "property_type": "apartment",
            "status": "active",
            "address_text": "Thu Duc, HCMC",
            "location_json": {},
            "geo": {},
            "tags": [],
            "attributes": {},
            "media": [],
            "source_type": "manual",
            "source_ref": None,
            "view_count": 0,
            "created_at": now,
            "updated_at": now,
            "deleted_at": None,
        }
        defaults.update(kwargs)
        self.__dict__.update(defaults)


class FakeListingService:
    def __init__(self):
        self.calls: list[tuple[str, tuple, dict]] = []
        self.list_result = ([FakeListing(id=11), FakeListing(id=12, title="Listing B")], 2)
        self.created = FakeListing(id=99)

    def list_listings(self, current_user: User, **filters):
        self.calls.append(("list", (current_user,), filters))
        return self.list_result

    def create_listing(self, current_user: User, payload: ListingCreate):
        self.calls.append(("create", (current_user, payload), {}))
        return self.created

    def get_listing(self, current_user: User, listing_id: int):
        self.calls.append(("get", (current_user, listing_id), {}))
        return FakeListing(id=listing_id)

    def update_listing(self, current_user: User, listing_id: int, payload: ListingUpdate):
        self.calls.append(("update", (current_user, listing_id, payload), {}))
        return FakeListing(id=listing_id, title=payload.title or "Listing A")

    def update_listing_status(self, current_user: User, listing_id: int, payload: ListingStatusUpdate):
        self.calls.append(("status", (current_user, listing_id, payload), {}))
        return FakeListing(id=listing_id, status=payload.status)

    def delete_listing(self, current_user: User, listing_id: int):
        self.calls.append(("delete", (current_user, listing_id), {}))
        return FakeListing(id=listing_id, status="inactive", deleted_at=datetime.now(timezone.utc))


class ExceptionRaisingService(FakeListingService):
    def __init__(self, exc: Exception):
        super().__init__()
        self.exc = exc

    def list_listings(self, current_user: User, **filters):
        raise self.exc

    def create_listing(self, current_user: User, payload: ListingCreate):
        raise self.exc

    def get_listing(self, current_user: User, listing_id: int):
        raise self.exc

    def update_listing(self, current_user: User, listing_id: int, payload: ListingUpdate):
        raise self.exc

    def update_listing_status(self, current_user: User, listing_id: int, payload: ListingStatusUpdate):
        raise self.exc

    def delete_listing(self, current_user: User, listing_id: int):
        raise self.exc


def make_user(*, tenant_id: int | None = 1, role_code: str = "TENANT_ADMIN", user_id: int = 1) -> User:
    return User(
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


def client_with_overrides(*, user: User | None = None, service: FakeListingService | None = None) -> TestClient:
    test_app: FastAPI = app
    test_app.dependency_overrides.clear()
    from app.api.dependencies.tenant import get_tenant_context
    from app.api.dependencies.rbac import permission_guard
    from app.services.listing import get_listing_service

    if user is None:
        user = make_user()
    if service is None:
        service = FakeListingService()

    async def override_tenant_context():
        return SimpleNamespace(tenant_id=user.tenant_id)

    def override_permission_guard(resource: str, action: str):
        async def _guard():
            if user is None:
                raise AuthenticationError()
            return user

        return _guard

    test_app.dependency_overrides[get_tenant_context] = override_tenant_context
    test_app.dependency_overrides[get_listing_service] = lambda: service
    test_app.dependency_overrides[permission_guard] = override_permission_guard
    return TestClient(test_app)


def teardown_function():
    app.dependency_overrides.clear()


def test_list_listings_success():
    service = FakeListingService()
    client = client_with_overrides(service=service)

    response = client.get("/api/v1/listings?limit=10&offset=0&status=active&keyword=Thu+Duc")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert body["limit"] == 10
    assert body["offset"] == 0
    assert len(body["items"]) == 2
    assert service.calls[0][0] == "list"
    assert service.calls[0][2]["status"] == "active"
    assert service.calls[0][2]["keyword"] == "Thu Duc"


def test_create_listing_success():
    service = FakeListingService()
    client = client_with_overrides(service=service)

    payload = {
        "title": "Listing A",
        "description": "Nice apartment",
        "price": 3500000000,
        "area": 72,
        "listing_type": "sale",
        "property_type": "apartment",
        "status": "draft",
        "address_text": "Thu Duc",
        "location_json": {},
        "geo": {},
        "tags": ["near_school"],
        "attributes": {"bedrooms": 2},
        "media": [],
    }
    response = client.post("/api/v1/listings", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == 99
    assert body["title"] == "Listing A"
    assert service.calls[0][0] == "create"


def test_get_listing_success():
    client = client_with_overrides()

    response = client.get("/api/v1/listings/123")

    assert response.status_code == 200
    assert response.json()["id"] == 123


def test_update_listing_success():
    service = FakeListingService()
    client = client_with_overrides(service=service)

    response = client.patch("/api/v1/listings/123", json={"title": "Updated title", "status": "active"})

    assert response.status_code == 200
    assert response.json()["id"] == 123
    assert response.json()["title"] == "Updated title"
    assert service.calls[0][0] == "update"


def test_update_listing_status_success():
    service = FakeListingService()
    client = client_with_overrides(service=service)

    response = client.patch("/api/v1/listings/123/status", json={"status": "inactive"})

    assert response.status_code == 200
    assert response.json()["status"] == "inactive"
    assert service.calls[0][0] == "status"


def test_delete_listing_success():
    service = FakeListingService()
    client = client_with_overrides(service=service)

    response = client.delete("/api/v1/listings/123")

    assert response.status_code == 200
    assert response.json()["id"] == 123
    assert response.json()["status"] == "inactive"
    assert service.calls[0][0] == "delete"


def test_create_listing_rejects_invalid_status_from_schema():
    client = client_with_overrides()
    payload = {
        "title": "Listing A",
        "description": "Nice apartment",
        "price": 3500000000,
        "area": 72,
        "listing_type": "sale",
        "property_type": "apartment",
        "status": "paused",
        "address_text": "Thu Duc",
        "location_json": {},
        "geo": {},
        "tags": [],
        "attributes": {},
        "media": [],
    }

    response = client.post("/api/v1/listings", json=payload)

    assert response.status_code == 422


def test_update_listing_status_rejects_invalid_status_from_schema():
    client = client_with_overrides()

    response = client.patch("/api/v1/listings/123/status", json={"status": "paused"})

    assert response.status_code == 422


def test_list_listing_rejects_negative_price_filter():
    client = client_with_overrides()

    response = client.get("/api/v1/listings?min_price=-1")

    assert response.status_code == 422


def test_permission_denied_is_bubbled_from_service():
    client = client_with_overrides(service=ExceptionRaisingService(PermissionDeniedError("Not enough permissions")))

    response = client.get("/api/v1/listings")

    assert response.status_code == 403
    assert response.json()["detail"] == "Not enough permissions"


def test_listing_not_found_is_bubbled_from_service():
    client = client_with_overrides(service=ExceptionRaisingService(ListingNotFoundError()))

    response = client.get("/api/v1/listings/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Listing not found"


def test_listing_validation_error_is_bubbled_from_service():
    client = client_with_overrides(service=ExceptionRaisingService(ListingValidationError("Invalid listing status: paused")))

    response = client.patch("/api/v1/listings/123/status", json={"status": "inactive"})

    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid listing status: paused"


def test_listing_forbidden_error_is_bubbled_from_service():
    client = client_with_overrides(service=ExceptionRaisingService(ListingForbiddenError()))

    response = client.delete("/api/v1/listings/123")

    assert response.status_code == 403
    assert response.json()["detail"] == "You do not have permission to modify this listing"


def test_tenant_scope_missing_is_rejected():
    client = client_with_overrides(user=make_user(tenant_id=None))

    response = client.post(
        "/api/v1/listings",
        json={
            "title": "Listing A",
            "description": "Nice apartment",
            "price": 3500000000,
            "area": 72,
            "listing_type": "sale",
            "property_type": "apartment",
            "status": "draft",
            "address_text": "Thu Duc",
            "location_json": {},
            "geo": {},
            "tags": [],
            "attributes": {},
            "media": [],
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Tenant scope required"


def test_role_without_permission_is_rejected_by_guard():
    user = make_user(role_code="BROKER")
    client = client_with_overrides(user=user)

    response = client.delete("/api/v1/listings/123")

    assert response.status_code in {401, 403}
