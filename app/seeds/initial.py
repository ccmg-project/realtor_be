"""Initial database seed for auth bootstrap."""
from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.analytics import DailyStats, SyncJob
from app.models.audit import ActivityLog, AuditLog
from app.models.chat import ChatMessage, ChatSession
from app.models.client import Client, ClientListing
from app.models.listing import ImportJob, Listing
from app.models.search import SearchFeedback, SearchQuery
from app.models.user import Permission, Role, RolePermission, Tenant, User, UserSession
from app.security.passwords import hash_password

SEED_TENANT_SLUG = "realtor-demo"
SEED_ADMIN_EMAIL = "admin@realtor.ai"
SEED_TENANT_ADMIN_EMAIL = "tenantadmin@realtor.ai"
SEED_BROKER_EMAIL = "broker@realtor.ai"
SEED_PASSWORD = "sample-password"

PERMISSIONS = [
    {"code": "tenant.read", "resource": "tenant", "action": "read", "description": "Xem tenant"},
    {"code": "tenant.update", "resource": "tenant", "action": "update", "description": "Cập nhật tenant"},
    {"code": "user.manage", "resource": "user", "action": "manage", "description": "Quản lý user"},
    {"code": "role.manage", "resource": "role", "action": "manage", "description": "Quản lý role"},
    {"code": "listing.create", "resource": "listing", "action": "create", "description": "Tạo listing"},
    {"code": "listing.read", "resource": "listing", "action": "read", "description": "Xem listing"},
    {"code": "listing.update", "resource": "listing", "action": "update", "description": "Cập nhật listing"},
    {"code": "listing.delete", "resource": "listing", "action": "delete", "description": "Xóa listing"},
    {"code": "client.create", "resource": "client", "action": "create", "description": "Tạo khách hàng"},
    {"code": "client.read", "resource": "client", "action": "read", "description": "Xem khách hàng"},
    {"code": "client.update", "resource": "client", "action": "update", "description": "Cập nhật khách hàng"},
    {"code": "client.delete", "resource": "client", "action": "delete", "description": "Xóa khách hàng"},
    {"code": "search.read", "resource": "search", "action": "read", "description": "Tìm kiếm listing"},
    {"code": "search.create", "resource": "search", "action": "create", "description": "Lưu query tìm kiếm"},
    {"code": "chat.read", "resource": "chat", "action": "read", "description": "Xem hội thoại"},
    {"code": "chat.create", "resource": "chat", "action": "create", "description": "Gửi tin nhắn chat"},
]


def seed_dev_database(session: Session) -> None:
    tenant = session.scalar(select(Tenant).where(Tenant.slug == SEED_TENANT_SLUG))
    if tenant is None:
        tenant = Tenant(name="Realtor Demo", slug=SEED_TENANT_SLUG, status="active")
        session.add(tenant)
        session.flush()

    roles = _seed_roles(session, tenant.id)
    permissions = _seed_permissions(session)
    _seed_role_permissions(session, roles, permissions)
    _seed_users(session, tenant.id, roles)
    session.commit()


def clear_database(session: Session) -> None:
    """Delete all application data while keeping schema intact."""
    tables = [
        UserSession,
        SearchFeedback,
        SearchQuery,
        ActivityLog,
        AuditLog,
        ChatMessage,
        ChatSession,
        ClientListing,
        Client,
        ImportJob,
        Listing,
        SyncJob,
        DailyStats,
        RolePermission,
        Permission,
        User,
        Role,
        Tenant,
    ]

    for model in tables:
        session.execute(delete(model))
    session.commit()


def _seed_roles(session: Session, tenant_id: int) -> dict[str, Role]:
    existing_roles = list(session.scalars(select(Role).where(Role.tenant_id.in_([None, tenant_id]))).all())
    by_code = {role.code: role for role in existing_roles}

    role_specs = [
        {"tenant_id": None, "code": "SUPER_ADMIN", "name": "Super Admin", "description": "Toàn quyền quản trị hệ thống", "is_system": True},
        {"tenant_id": tenant_id, "code": "TENANT_ADMIN", "name": "Tenant Admin", "description": "Quản trị tenant", "is_system": True},
        {"tenant_id": tenant_id, "code": "BROKER", "name": "Broker", "description": "Môi giới sử dụng hệ thống", "is_system": True},
    ]

    for spec in role_specs:
        if spec["code"] not in by_code:
            role = Role(**spec)
            session.add(role)
            session.flush()
            by_code[role.code] = role

    return by_code


def _seed_permissions(session: Session) -> dict[str, Permission]:
    existing = {permission.code: permission for permission in session.scalars(select(Permission)).all()}
    for spec in PERMISSIONS:
        if spec["code"] not in existing:
            permission = Permission(**spec)
            session.add(permission)
            session.flush()
            existing[permission.code] = permission
    return existing


def _seed_role_permissions(session: Session, roles: dict[str, Role], permissions: dict[str, Permission]) -> None:
    mapping = {
        "SUPER_ADMIN": list(permissions.keys()),
        "TENANT_ADMIN": [
            "tenant.read",
            "tenant.update",
            "user.manage",
            "role.manage",
            "listing.create",
            "listing.read",
            "listing.update",
            "listing.delete",
            "client.create",
            "client.read",
            "client.update",
            "client.delete",
            "search.read",
            "search.create",
            "chat.read",
            "chat.create",
        ],
        "BROKER": [
            "listing.read",
            "listing.create",
            "listing.update",
            "client.create",
            "client.read",
            "client.update",
            "search.read",
            "search.create",
            "chat.read",
            "chat.create",
        ],
    }

    existing_pairs = {
        (role_permission.role_id, role_permission.permission_id)
        for role_permission in session.scalars(select(RolePermission)).all()
    }

    for role_code, permission_codes in mapping.items():
        role = roles[role_code]
        for permission_code in permission_codes:
            permission = permissions[permission_code]
            pair = (role.id, permission.id)
            if pair not in existing_pairs:
                session.add(RolePermission(role_id=role.id, permission_id=permission.id, effect="allow"))
                existing_pairs.add(pair)


def _seed_users(session: Session, tenant_id: int, roles: dict[str, Role]) -> None:
    existing_emails = {user.email for user in session.scalars(select(User)).all()}
    password_hash = hash_password(SEED_PASSWORD[:72])
    seed_users = [
        {
            "tenant_id": None,
            "email": SEED_ADMIN_EMAIL,
            "phone": "0900000000",
            "full_name": "Super Admin",
            "password_hash": password_hash,
            "status": "active",
            "role_id": roles["SUPER_ADMIN"].id,
        },
        {
            "tenant_id": tenant_id,
            "email": SEED_TENANT_ADMIN_EMAIL,
            "phone": "0900000001",
            "full_name": "Tenant Admin",
            "password_hash": password_hash,
            "status": "active",
            "role_id": roles["TENANT_ADMIN"].id,
        },
        {
            "tenant_id": tenant_id,
            "email": SEED_BROKER_EMAIL,
            "phone": "0900000002",
            "full_name": "Broker A",
            "password_hash": password_hash,
            "status": "active",
            "role_id": roles["BROKER"].id,
        },
    ]

    for spec in seed_users:
        if spec["email"] not in existing_emails:
            session.add(User(**spec))
            existing_emails.add(spec["email"])
