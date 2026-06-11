from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.dependencies import auth as auth_deps
from app.api.dependencies import rbac as rbac_deps
from app.api.api import api_router
from app.models.user import Permission, Role, RolePermission, User
from app.repositories.permission_repository import PermissionDatabaseService
from app.repositories.session_repository import SessionDatabaseService
from app.repositories.user_repository import UserDatabaseService
from app.security.passwords import hash_password
from app.seeds.initial import SEED_BROKER_EMAIL, SEED_TENANT_ADMIN_EMAIL, SEED_TENANT_SLUG, SEED_PASSWORD


def build_app() -> FastAPI:
    app = FastAPI()
    app.include_router(api_router, prefix="/api/v1")
    return app


def create_permission(db_session, code: str, resource: str, action: str) -> Permission:
    existing = db_session.query(Permission).filter(Permission.code == code).one_or_none()
    if existing is not None:
        return existing
    permission = Permission(code=code, resource=resource, action=action)
    db_session.add(permission)
    db_session.flush()
    return permission


def create_role(db_session, tenant_id: int | None, code: str, name: str) -> Role:
    role = Role(tenant_id=tenant_id, code=code, name=name, description=name, is_system=False)
    db_session.add(role)
    db_session.flush()
    return role


def create_user(db_session, *, tenant_id: int | None, email: str, full_name: str, role_id: int | None) -> User:
    user = User(
        tenant_id=tenant_id,
        email=email,
        full_name=full_name,
        password_hash=hash_password("Password123!"),
        status="active",
        role_id=role_id,
    )
    db_session.add(user)
    db_session.flush()
    db_session.refresh(user)
    return user


def seed_role_context(db_session):
    user_db = UserDatabaseService(db_session)
    tenant = user_db.find_tenant_by_slug(SEED_TENANT_SLUG)
    assert tenant is not None, "seed tenant missing; run seed first"

    permission_db = PermissionDatabaseService(db_session)
    role_read = create_permission(db_session, "role.read", "role", "read")
    role_write = create_permission(db_session, "role.write", "role", "write")
    listing_read = create_permission(db_session, "listing.read", "listing", "read")

    tenant_admin = user_db.find_by_email(SEED_TENANT_ADMIN_EMAIL)
    broker = user_db.find_by_email(SEED_BROKER_EMAIL)
    assert tenant_admin is not None
    assert broker is not None

    if tenant_admin.role is None:
        tenant_admin_role = create_role(db_session, tenant.id, "TENANT_ADMIN_TEST", "Tenant Admin Test")
        db_session.add_all([
            RolePermission(role_id=tenant_admin_role.id, permission_id=role_read.id),
            RolePermission(role_id=tenant_admin_role.id, permission_id=role_write.id),
            RolePermission(role_id=tenant_admin_role.id, permission_id=listing_read.id),
        ])
        tenant_admin.role_id = tenant_admin_role.id
        db_session.flush()
    else:
        tenant_admin_role = tenant_admin.role

    if broker.role is None:
        broker_role = create_role(db_session, tenant.id, "BROKER_TEST", "Broker Test")
        db_session.add(RolePermission(role_id=broker_role.id, permission_id=listing_read.id))
        broker.role_id = broker_role.id
        db_session.flush()
    else:
        broker_role = broker.role

    db_session.commit()
    db_session.refresh(tenant_admin)
    db_session.refresh(broker)
    return {
        "tenant": tenant,
        "tenant_admin": tenant_admin,
        "broker": broker,
        "tenant_admin_role": tenant_admin_role,
        "broker_role": broker_role,
        "permission_db": permission_db,
    }


def test_login_returns_user_role_and_permissions(db_session):
    seed_role_context(db_session)
    app = build_app()

    app.dependency_overrides[auth_deps.build_user_db] = lambda: UserDatabaseService(db_session)
    app.dependency_overrides[auth_deps.build_session_db] = lambda: SessionDatabaseService(db_session)

    client = TestClient(app)
    response = client.post(
        "/api/v1/auth/login",
        json={"email": SEED_TENANT_ADMIN_EMAIL, "password": SEED_PASSWORD},
    )
    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["user"]["email"] == SEED_TENANT_ADMIN_EMAIL
    assert payload["user"]["role_code"] is not None
    assert isinstance(payload["user"]["permissions"], list)


def test_auth_me_returns_role_context(db_session):
    seed_role_context(db_session)
    app = build_app()

    user_db = UserDatabaseService(db_session)
    current_user = user_db.find_by_email(SEED_TENANT_ADMIN_EMAIL)
    assert current_user is not None

    app.dependency_overrides[auth_deps.get_current_user] = lambda: current_user
    client = TestClient(app)
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["email"] == SEED_TENANT_ADMIN_EMAIL
    assert payload["role_code"] is not None
    assert "permissions" not in payload


def test_roles_me_returns_permissions(db_session):
    seed_role_context(db_session)
    app = build_app()

    user_db = UserDatabaseService(db_session)
    current_user = user_db.find_by_email(SEED_TENANT_ADMIN_EMAIL)
    assert current_user is not None

    app.dependency_overrides[auth_deps.get_current_user] = lambda: current_user
    client = TestClient(app)
    response = client.get("/api/v1/roles/me")
    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["email"] == SEED_TENANT_ADMIN_EMAIL
    assert payload["role_code"] is not None
    assert isinstance(payload["permissions"], list)
    assert any(p["resource"] == "role" for p in payload["permissions"])


def test_roles_user_endpoint_returns_target_role_permissions(db_session):
    seed_role_context(db_session)
    app = build_app()

    user_db = UserDatabaseService(db_session)
    current_user = user_db.find_by_email(SEED_TENANT_ADMIN_EMAIL)
    target_user = user_db.find_by_email(SEED_BROKER_EMAIL)
    assert current_user is not None
    assert target_user is not None

    app.dependency_overrides[auth_deps.get_current_user] = lambda: current_user
    client = TestClient(app)
    response = client.get(f"/api/v1/roles/users/{target_user.id}")
    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["id"] == target_user.id
    assert payload["email"] == SEED_BROKER_EMAIL
    assert payload["role_code"] is not None
    assert isinstance(payload["permissions"], list)


def test_roles_detail_requires_permission_for_non_self(db_session):
    seed_role_context(db_session)
    app = build_app()

    user_db = UserDatabaseService(db_session)
    current_user = user_db.find_by_email(SEED_BROKER_EMAIL)
    assert current_user is not None

    app.dependency_overrides[auth_deps.get_current_user] = lambda: current_user
    app.dependency_overrides[rbac_deps.build_permission_db] = lambda: PermissionDatabaseService(db_session)
    client = TestClient(app)
    response = client.get("/api/v1/roles/1")
    assert response.status_code in (403, 404)


def test_roles_me_without_auth_is_rejected(db_session):
    seed_role_context(db_session)
    app = build_app()
    client = TestClient(app)
    response = client.get("/api/v1/roles/me")
    assert response.status_code == 401


def test_list_roles_with_permissions_success(db_session):
    context = seed_role_context(db_session)
    app = build_app()

    app.dependency_overrides[auth_deps.get_current_user] = lambda: context["tenant_admin"]
    app.dependency_overrides[rbac_deps.build_permission_db] = lambda: PermissionDatabaseService(db_session)
    client = TestClient(app)
    
    response = client.get("/api/v1/roles/permissions")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    data = body["data"]
    assert isinstance(data, list)
    assert len(data) > 0
    has_perms = any(len(role["permissions"]) > 0 for role in data)
    assert has_perms is True


def test_get_role_permissions_success(db_session):
    context = seed_role_context(db_session)
    app = build_app()

    app.dependency_overrides[auth_deps.get_current_user] = lambda: context["tenant_admin"]
    app.dependency_overrides[rbac_deps.build_permission_db] = lambda: PermissionDatabaseService(db_session)
    client = TestClient(app)
    
    role_id = context["tenant_admin_role"].id
    response = client.get(f"/api/v1/roles/{role_id}/permissions")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    data = body["data"]
    assert isinstance(data, list)
    assert len(data) > 0
    assert "code" in data[0]
    assert "resource" in data[0]
    assert "action" in data[0]


def test_get_role_permissions_not_found(db_session):
    context = seed_role_context(db_session)
    app = build_app()

    app.dependency_overrides[auth_deps.get_current_user] = lambda: context["tenant_admin"]
    app.dependency_overrides[rbac_deps.build_permission_db] = lambda: PermissionDatabaseService(db_session)
    client = TestClient(app)
    
    response = client.get("/api/v1/roles/99999/permissions")
    assert response.status_code == 404
