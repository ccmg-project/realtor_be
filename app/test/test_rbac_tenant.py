from __future__ import annotations

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api.dependencies.rbac import permission_guard
from app.models.client import Client
from app.models.listing import Listing
from app.models.user import Role, User
from app.repositories.client_repository import ClientDatabaseService
from app.repositories.listing_repository import ListingDatabaseService
from app.repositories.permission_repository import PermissionDatabaseService
from app.repositories.user_repository import UserDatabaseService
from app.security.exceptions import PermissionDeniedError
from app.security.rbac import can_access, require_permission
from app.security.tenant import require_tenant_scope, scope_to_tenant
from app.seeds.initial import SEED_BROKER_EMAIL, SEED_TENANT_ADMIN_EMAIL, SEED_TENANT_SLUG


@pytest.fixture()
def seeded_context(db_session):
    user_db = UserDatabaseService(db_session)
    tenant = user_db.find_tenant_by_slug(SEED_TENANT_SLUG)
    assert tenant is not None, "seed tenant missing; run app.cli.db seed first"

    broker = user_db.find_by_email(SEED_BROKER_EMAIL)
    tenant_admin = user_db.find_by_email(SEED_TENANT_ADMIN_EMAIL)
    assert broker is not None, "seed broker missing; run app.cli.db seed first"
    assert tenant_admin is not None, "seed tenant admin missing; run app.cli.db seed first"

    listing_db = ListingDatabaseService(db_session)
    client_db = ClientDatabaseService(db_session)
    permission_db = PermissionDatabaseService(db_session)

    own_listing = db_session.scalars(select(Listing).where(Listing.tenant_id == tenant.id).order_by(Listing.id.asc())).first()
    own_client = db_session.scalars(select(Client).where(Client.tenant_id == tenant.id).order_by(Client.id.asc())).first()

    other_tenant = user_db.find_tenant_by_slug(f"{SEED_TENANT_SLUG}-other")
    if other_tenant is None:
        from app.models.user import Tenant as TenantModel

        other_tenant = TenantModel(name="Other Tenant", slug=f"{SEED_TENANT_SLUG}-other", status="active")
        db_session.add(other_tenant)
        db_session.flush()
        db_session.add_all(
            [
                Listing(tenant_id=other_tenant.id, title="Other tenant listing", listing_type="sale", property_type="apartment", price=1, area=1),
                Client(tenant_id=other_tenant.id, broker_user_id=broker.id, full_name="Other tenant client"),
            ]
        )
        db_session.commit()

    other_listing = db_session.scalars(select(Listing).where(Listing.tenant_id == other_tenant.id).order_by(Listing.id.asc())).first()
    other_client = db_session.scalars(select(Client).where(Client.tenant_id == other_tenant.id).order_by(Client.id.asc())).first()

    return {
        "tenant": tenant,
        "broker": broker,
        "tenant_admin": tenant_admin,
        "listing_db": listing_db,
        "client_db": client_db,
        "permission_db": permission_db,
        "own_listing": own_listing,
        "own_client": own_client,
        "other_listing": other_listing,
        "other_client": other_client,
    }


def test_require_tenant_scope_rejects_missing_tenant(db_session, seeded_context):
    from app.models.user import User as UserModel

    tenantless_user = UserModel(
        tenant_id=None,
        email="tenantless@realtor.ai",
        full_name="Tenantless User",
        password_hash="hash",
        status="active",
        role_id=seeded_context["tenant_admin"].role_id,
    )
    db_session.add(tenantless_user)
    db_session.commit()

    with pytest.raises(PermissionDeniedError):
        require_tenant_scope(tenantless_user)


def test_require_tenant_scope_rejects_tenant_mismatch(db_session, seeded_context):
    from app.models.user import User as UserModel

    other_tenant_user = (
        db_session.query(UserModel)
        .filter(UserModel.email == "other-tenant@realtor.ai", UserModel.tenant_id == seeded_context["other_listing"].tenant_id)
        .one_or_none()
    )
    if other_tenant_user is None:
        other_tenant_user = UserModel(
            tenant_id=seeded_context["other_listing"].tenant_id,
            email="other-tenant@realtor.ai",
            full_name="Other Tenant User",
            password_hash="hash",
            status="active",
            role_id=seeded_context["tenant_admin"].role_id,
        )
        db_session.add(other_tenant_user)
        db_session.commit()

    with pytest.raises(PermissionDeniedError):
        require_tenant_scope(other_tenant_user, tenant_id=seeded_context["tenant"].id)


def test_require_tenant_scope_allows_super_admin_cross_tenant(db_session, seeded_context):
    super_role = Role(tenant_id=None, code="SUPER_ADMIN", name="Super Admin", description="System admin", is_system=True)
    db_session.add(super_role)
    db_session.flush()

    super_admin = User(
        tenant_id=None,
        email="superadmin@realtor.ai",
        full_name="Super Admin",
        password_hash="hash",
        status="active",
        role_id=super_role.id,
    )
    db_session.add(super_admin)
    db_session.commit()

    context = require_tenant_scope(super_admin, tenant_id=seeded_context["tenant"].id)
    assert context.tenant_id == seeded_context["tenant"].id
    assert context.is_super_admin is True


def test_scope_to_tenant_adds_where_clause():
    stmt = select(Listing)
    scoped = scope_to_tenant(stmt, Listing, 7)
    assert "tenant_id" in str(scoped)


def test_rbac_allows_seed_permissions(seeded_context):
    permission_db = seeded_context["permission_db"]
    assert can_access(permission_db, user=seeded_context["broker"], resource="listing", action="read", tenant_id=seeded_context["tenant"].id)
    assert not can_access(permission_db, user=seeded_context["broker"], resource="listing", action="delete", tenant_id=seeded_context["tenant"].id)


def test_require_permission_denies_missing_permission(seeded_context):
    permission_db = seeded_context["permission_db"]
    with pytest.raises(PermissionDeniedError):
        require_permission(permission_db, user=seeded_context["broker"], resource="listing", action="delete", tenant_id=seeded_context["tenant"].id)


def test_repository_scopes_cross_tenant_data(seeded_context):
    listing_db = seeded_context["listing_db"]
    client_db = seeded_context["client_db"]

    assert seeded_context["own_listing"] is not None
    assert seeded_context["own_client"] is not None
    assert seeded_context["other_listing"] is not None
    assert seeded_context["other_client"] is not None

    assert listing_db.find_by_id(seeded_context["own_listing"].id, tenant_id=seeded_context["tenant"].id) is not None
    assert listing_db.find_by_id(seeded_context["other_listing"].id, tenant_id=seeded_context["tenant"].id) is None
    assert client_db.find_by_id(seeded_context["own_client"].id, tenant_id=seeded_context["tenant"].id) is not None
    assert client_db.find_by_id(seeded_context["other_client"].id, tenant_id=seeded_context["tenant"].id) is None


def test_router_integration_permission_guard_allows_authorized_user(seeded_context):
    app = FastAPI()

    from app.api.dependencies import auth as auth_deps
    from app.api.dependencies import rbac as rbac_deps

    def build_permission_db_override():
        return seeded_context["permission_db"]

    def get_current_user_override():
        return seeded_context["broker"]

    app.dependency_overrides[rbac_deps.build_permission_db] = build_permission_db_override
    app.dependency_overrides[auth_deps.get_current_user] = get_current_user_override

    app.add_api_route(
        "/secure",
        lambda current_user=Depends(permission_guard("listing", "read")): {"email": current_user.email},
        methods=["GET"],
    )

    client = TestClient(app)
    response = client.get("/secure")
    assert response.status_code == 200
    assert response.json() == {"email": SEED_BROKER_EMAIL}
