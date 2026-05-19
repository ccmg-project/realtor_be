from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import app
from app.models.user import User
from app.security.exceptions import AuthenticationError, PermissionDeniedError
from app.services.search import get_search_service


class FakeListing:
    def __init__(self, **kwargs):
        now = datetime.now(timezone.utc)
        defaults = {
            "id": 1,
            "tenant_id": 1,
            "title": "Listing A",
            "price": 3000000000,
            "area": 72,
            "listing_type": "sale",
            "property_type": "apartment",
            "status": "active",
            "address_text": "Thu Duc, HCMC",
            "created_at": now,
            "updated_at": now,
            "deleted_at": None,
        }
        defaults.update(kwargs)
        self.__dict__.update(defaults)


class FakeSearchService:
    def __init__(self):
        self.calls: list[tuple[str, tuple, dict]] = []
        self.result = {
            "items": [FakeListing(id=11), FakeListing(id=12, title="Listing B")],
            "total": 2,
            "limit": 20,
            "offset": 0,
            "query_text": "thu duc",
            "search_query_id": 123,
            "applied_filters": {
                "status": "active",
                "listing_type": "sale",
                "property_type": "house",
                "min_price": 1000000000,
                "max_price": 5000000000,
                "min_area": 50,
                "max_area": 150,
                "location_json": {
                    "province": "79",
                    "district": "762",
                    "ward": "26827",
                    "street": "Đặng Văn Bi",
                    "number": "163",
                },
                "tag": "Ô tô",
                "min_front": 4,
                "max_front": 8,
                "min_room": 1,
                "max_room": 3,
                "min_toilet": 1,
                "max_toilet": 2,
                "min_floor": 1,
                "max_floor": 5,
                "limit": 20,
                "offset": 0,
                "sort_by": "created_at",
                "sort_order": "desc",
            },
        }
        self.search_db = SimpleNamespace(save_feedback=MagicMock(return_value=None))

    def search_listings(self, current_user: User, payload):
        self.calls.append(("search", (current_user, payload), {}))
        return self.result

    def log_feedback(self, current_user: User, payload):
        self.calls.append(("feedback", (current_user, payload), {}))
        return SimpleNamespace(saved=1)


class ExceptionRaisingSearchService(FakeSearchService):
    def __init__(self, exc: Exception):
        super().__init__()
        self.exc = exc

    def search_listings(self, current_user: User, payload):
        raise self.exc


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


def client_with_overrides(*, user: SimpleNamespace | None = None, service: FakeSearchService | None = None) -> TestClient:
    test_app: FastAPI = app
    test_app.dependency_overrides.clear()
    from app.api.dependencies.auth import get_current_user
    from app.api.dependencies.rbac import permission_guard
    from app.api.dependencies.tenant import get_tenant_context

    if user is None:
        user = make_user()
    if service is None:
        service = FakeSearchService()

    async def override_tenant_context():
        if user.tenant_id is None and user.role.code != "SUPER_ADMIN":
            raise PermissionDeniedError("Missing tenant context")
        return SimpleNamespace(tenant_id=user.tenant_id)

    async def override_get_current_user():
        if user is None:
            raise AuthenticationError("User not found in test override")
        return user

    def override_permission_guard(_resource: str, _action: str):
        return override_get_current_user

    test_app.dependency_overrides[get_tenant_context] = override_tenant_context
    test_app.dependency_overrides[get_current_user] = override_get_current_user
    test_app.dependency_overrides[permission_guard] = override_permission_guard
    test_app.dependency_overrides[get_search_service] = lambda: service

    return TestClient(test_app)


def teardown_function():
    app.dependency_overrides.clear()


def test_search_listings_post_success():
    service = FakeSearchService()
    client = client_with_overrides(service=service)

    response = client.post(
        "/api/v1/search",
        json={
            "query_text": "Đặng Văn Bi 163",
            "status": "active",
            "listing_type": "sale",
            "property_type": "house",
            "min_price": 1000000000,
            "max_price": 5000000000,
            "min_area": 50,
            "max_area": 150,
            "location_json": {
                "province": "79",
                "district": "762",
                "ward": "26827",
                "street": "Đặng Văn Bi",
                "number": "163",
            },
            "tag": "Ô tô",
            "min_front": 4,
            "max_front": 8,
            "min_room": 1,
            "max_room": 3,
            "min_toilet": 1,
            "max_toilet": 2,
            "min_floor": 1,
            "max_floor": 5,
            "limit": 20,
            "offset": 0,
            "sort_by": "created_at",
            "sort_order": "desc",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["total"] == 2
    assert body["data"]["search_query_id"] == 123
    assert service.calls[0][0] == "search"


def test_search_listings_post_returns_query_id_when_service_logs_it():
    service = FakeSearchService()
    service.result = {**service.result, "search_query_id": 987}
    client = client_with_overrides(service=service)

    response = client.post(
        "/api/v1/search",
        json={
            "query_text": "thu duc",
            "location_json": {"district": "762"},
            "limit": 20,
            "offset": 0,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["search_query_id"] == 987


def test_search_feedback_success():
    service = FakeSearchService()
    client = client_with_overrides(service=service)

    response = client.post(
        "/api/v1/search/feedback",
        json={"search_query_id": 10, "listing_id": 11, "feedback_type": "click"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["saved"] == 1
    assert service.calls[0][0] == "feedback"


def test_tenant_scope_missing_is_rejected():
    client = client_with_overrides(user=make_user(tenant_id=None))

    response = client.post(
        "/api/v1/search",
        json={"query_text": "Thu Duc", "location_json": {"district": "762"}, "limit": 20, "offset": 0},
    )

    assert response.status_code == 403
    body = response.json()
    assert body["success"] is False
    assert body["message"] == "Missing tenant context"


def test_permission_denied_is_bubbled_from_service():
    client = client_with_overrides(service=ExceptionRaisingSearchService(PermissionDeniedError("Not enough permissions")))

    response = client.post(
        "/api/v1/search",
        json={"query_text": "Thu Duc", "location_json": {"district": "762"}, "limit": 20, "offset": 0},
    )

    assert response.status_code == 403
    body = response.json()
    assert body["success"] is False
    assert body["message"] == "Not enough permissions"
