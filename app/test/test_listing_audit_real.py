from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.api import api_router
from app.api.dependencies import auth as auth_deps
from app.api.dependencies import rbac as rbac_deps
from app.models.audit import AuditLog
from app.models.listing import Listing
from app.models.user import Tenant, User
from app.repositories.permission_repository import PermissionDatabaseService
from app.repositories.session_repository import SessionDatabaseService
from app.repositories.user_repository import UserDatabaseService
from app.seeds.initial import SEED_PASSWORD, SEED_TENANT_ADMIN_EMAIL
from app.security.exceptions import ListingForbiddenError


@pytest.fixture()
def app_with_api() -> FastAPI:
    test_app = FastAPI()
    test_app.include_router(api_router, prefix="/api/v1")
    return test_app


@pytest.fixture()
def api_client(db_session, app_with_api: FastAPI):
    user_db = UserDatabaseService(db_session)
    session_db = SessionDatabaseService(db_session)
    permission_db = PermissionDatabaseService(db_session)

    app_with_api.dependency_overrides[auth_deps.build_user_db] = lambda: user_db
    app_with_api.dependency_overrides[auth_deps.build_session_db] = lambda: session_db
    app_with_api.dependency_overrides[rbac_deps.build_permission_db] = lambda: permission_db

    with TestClient(app_with_api) as client:
        yield client

    app_with_api.dependency_overrides.clear()


@pytest.fixture()
def tenant_admin_user(db_session) -> User:
    user = db_session.query(User).filter(User.email == SEED_TENANT_ADMIN_EMAIL).one()
    db_session.refresh(user)
    return user


@pytest.fixture()
def tenant_admin_auth(api_client: TestClient) -> dict[str, Any]:
    response = api_client.post(
        "/api/v1/auth/login",
        json={"email": SEED_TENANT_ADMIN_EMAIL, "password": SEED_PASSWORD},
    )
    assert response.status_code == 200, response.text
    body = response.json()["data"]
    return {
        "access_token": body["tokens"]["access_token"],
        "refresh_token": body["tokens"]["refresh_token"],
        "user": body["user"],
    }


@pytest.fixture()
def auth_headers(tenant_admin_auth: dict[str, Any]) -> dict[str, str]:
    return {"Authorization": f"Bearer {tenant_admin_auth['access_token']}"}


@pytest.fixture()
def created_listing_id(api_client: TestClient, auth_headers: dict[str, str]) -> int:
    payload = {
        "title": "Audit Test Listing",
        "description": "created for audit tests",
        "price": 4200000000,
        "area": 88,
        "listing_type": "sale",
        "property_type": "apartment",
        "status": "draft",
        "address_text": "123 Audit Street",
        "location_json": {"province": "HCMC", "district": "Thu Duc"},
        "geo": {"lat": 10.1, "lng": 106.7},
        "tags": ["audit", "test"],
        "attributes": {"bedrooms": 2},
        "media": [],
    }
    response = api_client.post("/api/v1/listings", json=payload, headers=auth_headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]["id"]


def _audit_rows(db_session, listing_id: int) -> list[AuditLog]:
    return (
        db_session.query(AuditLog)
        .filter(AuditLog.resource_type == "listing", AuditLog.resource_id == listing_id)
        .order_by(AuditLog.created_at.asc(), AuditLog.id.asc())
        .all()
    )


def _listing_by_id(db_session, listing_id: int) -> Listing:
    return db_session.query(Listing).filter(Listing.id == listing_id).one()


def test_login_with_seed_tenant_admin_returns_tokens(api_client: TestClient):
    response = api_client.post(
        "/api/v1/auth/login",
        json={"email": SEED_TENANT_ADMIN_EMAIL, "password": SEED_PASSWORD},
    )

    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["user"]["email"] == SEED_TENANT_ADMIN_EMAIL
    assert payload["tokens"]["access_token"]
    assert payload["tokens"]["refresh_token"]


def test_create_listing_writes_audit_record(api_client: TestClient, auth_headers: dict[str, str], db_session):
    response = api_client.post(
        "/api/v1/listings",
        json={
            "title": "Create Audit Listing",
            "description": "create audit",
            "price": 5100000000,
            "area": 95,
            "listing_type": "sale",
            "property_type": "house",
            "status": "draft",
            "address_text": "Audit Create Address",
            "location_json": {"province": "HCMC"},
            "geo": {},
            "tags": [],
            "attributes": {},
            "media": [],
        },
        headers=auth_headers,
    )

    assert response.status_code == 200, response.text
    listing_id = response.json()["data"]["id"]
    audit_rows = _audit_rows(db_session, listing_id)
    assert len(audit_rows) == 1
    assert audit_rows[0].action == "listing.created"
    assert audit_rows[0].actor_user_id is not None
    assert audit_rows[0].tenant_id is not None
    assert audit_rows[0].before_json == {}
    assert audit_rows[0].after_json["title"] == "Create Audit Listing"


def test_update_listing_writes_audit_record(api_client: TestClient, auth_headers: dict[str, str], created_listing_id: int, db_session):
    response = api_client.patch(
        f"/api/v1/listings/{created_listing_id}",
        json={"title": "Updated Audit Listing", "price": 5300000000},
        headers=auth_headers,
    )

    assert response.status_code == 200, response.text
    audit_rows = _audit_rows(db_session, created_listing_id)
    assert any(row.action == "listing.updated" for row in audit_rows)
    updated_row = next(row for row in audit_rows if row.action == "listing.updated")
    assert updated_row.before_json["title"] == "Audit Test Listing"
    assert updated_row.after_json["title"] == "Updated Audit Listing"
    assert updated_row.after_json["price"] == 5300000000.0


def test_status_change_writes_audit_record(api_client: TestClient, auth_headers: dict[str, str], created_listing_id: int, db_session):
    response = api_client.patch(
        f"/api/v1/listings/{created_listing_id}/status",
        json={"status": "active"},
        headers=auth_headers,
    )

    assert response.status_code == 200, response.text
    audit_rows = _audit_rows(db_session, created_listing_id)
    assert any(row.action == "listing.status_changed" for row in audit_rows)
    status_row = next(row for row in audit_rows if row.action == "listing.status_changed")
    assert status_row.before_json["status"] == "draft"
    assert status_row.after_json["status"] == "active"


def test_delete_listing_writes_audit_record(api_client: TestClient, auth_headers: dict[str, str], created_listing_id: int, db_session):
    response = api_client.delete(f"/api/v1/listings/{created_listing_id}", headers=auth_headers)

    assert response.status_code == 200, response.text
    audit_rows = _audit_rows(db_session, created_listing_id)
    assert any(row.action == "listing.deleted" for row in audit_rows)
    delete_row = next(row for row in audit_rows if row.action == "listing.deleted")
    assert delete_row.before_json["deleted_at"] is None
    assert delete_row.after_json["deleted_at"] is not None
    listing = _listing_by_id(db_session, created_listing_id)
    assert listing.deleted_at is not None


def test_listing_list_excludes_soft_deleted_listing(api_client: TestClient, auth_headers: dict[str, str], created_listing_id: int):
    response = api_client.delete(f"/api/v1/listings/{created_listing_id}", headers=auth_headers)
    assert response.status_code == 200, response.text

    list_response = api_client.get("/api/v1/listings?limit=100&offset=0", headers=auth_headers)
    assert list_response.status_code == 200
    items = list_response.json()["data"]["items"]
    assert all(item["id"] != created_listing_id for item in items)


def test_tenant_admin_can_view_listing_details(api_client: TestClient, auth_headers: dict[str, str], created_listing_id: int):
    response = api_client.get(f"/api/v1/listings/{created_listing_id}", headers=auth_headers)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["id"] == created_listing_id


def test_invalid_listing_status_is_rejected(api_client: TestClient, auth_headers: dict[str, str], created_listing_id: int):
    response = api_client.patch(
        f"/api/v1/listings/{created_listing_id}/status",
        json={"status": "paused"},
        headers=auth_headers,
    )

    assert response.status_code == 422
    body = response.json()
    assert body.get("success") is False or "detail" in body


def test_validation_error_on_negative_price(api_client: TestClient, auth_headers: dict[str, str]):
    response = api_client.post(
        "/api/v1/listings",
        json={
            "title": "Invalid Price Listing",
            "description": "should fail",
            "price": -1,
            "area": 88,
            "listing_type": "sale",
            "property_type": "house",
            "status": "draft",
            "address_text": "123 Audit Street",
            "location_json": {},
            "geo": {},
            "tags": [],
            "attributes": {},
            "media": [],
        },
        headers=auth_headers,
    )

    assert response.status_code == 422


def test_broker_cannot_modify_others_listing(api_client: TestClient, db_session, tenant_admin_auth: dict[str, Any]):
    user_db = UserDatabaseService(db_session)
    broker = user_db.find_by_email("broker@realtor.ai")
    assert broker is not None

    login_response = api_client.post(
        "/api/v1/auth/login",
        json={"email": broker.email, "password": SEED_PASSWORD},
    )
    assert login_response.status_code == 200, login_response.text
    broker_token = login_response.json()["data"]["tokens"]["access_token"]
    broker_headers = {"Authorization": f"Bearer {broker_token}"}

    create_response = api_client.post(
        "/api/v1/listings",
        json={
            "title": "Admin Owned Listing",
            "description": "ownership check",
            "price": 6100000000,
            "area": 105,
            "listing_type": "sale",
            "property_type": "house",
            "status": "draft",
            "address_text": "Owned by admin",
            "location_json": {},
            "geo": {},
            "tags": [],
            "attributes": {},
            "media": [],
        },
        headers={"Authorization": f"Bearer {tenant_admin_auth['access_token']}"},
    )
    assert create_response.status_code == 200, create_response.text
    listing_id = create_response.json()["data"]["id"]

    update_response = api_client.patch(
        f"/api/v1/listings/{listing_id}",
        json={"title": "Broker attack"},
        headers=broker_headers,
    )

    assert update_response.status_code == 403
    body = update_response.json()
    assert body.get("success") is False or "detail" in body

    delete_response = api_client.delete(f"/api/v1/listings/{listing_id}", headers=broker_headers)
    assert delete_response.status_code == 403
    body = delete_response.json()
    assert body.get("success") is False or "detail" in body


def test_tenant_isolation_blocks_cross_tenant_access(api_client: TestClient, db_session, auth_headers: dict[str, str]):
    other_tenant = db_session.query(Tenant).filter(Tenant.id != 1).first()
    assert other_tenant is not None, "Need at least one second tenant in seeded test DB"

    foreign_listing = Listing(
        tenant_id=other_tenant.id,
        created_by=None,
        updated_by=None,
        owner_user_id=None,
        title="Foreign Tenant Listing",
        description="should never be visible",
        price=1000000000,
        area=50,
        listing_type="sale",
        property_type="house",
        status="draft",
        address_text="Foreign",
        location_json={},
        geo={},
        tags=[],
        attributes={},
        media=[],
        source_type="manual",
        source_ref="foreign-1",
        view_count=0,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        deleted_at=None,
    )
    db_session.add(foreign_listing)
    db_session.commit()
    db_session.refresh(foreign_listing)

    response = api_client.get(f"/api/v1/listings/{foreign_listing.id}", headers=auth_headers)
    assert response.status_code in (403, 404)
    if response.status_code == 403:
        assert response.json().get("success") is False or "detail" in response.json()
