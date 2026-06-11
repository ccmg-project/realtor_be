"""Initial database seed for auth bootstrap."""
from __future__ import annotations

from sqlalchemy import delete, inspect, select, or_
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
SEED_TENANT_ADMIN_2_EMAIL = "tenantadmin2@realtor.ai"
SEED_BROKER_EMAIL = "broker@realtor.ai"
SEED_PASSWORD = "B@ncutewa10304"
SEED_LEGACY_TENANT_NAME = "Realtor Demo"

SEED_TENANT_2_SLUG = "realtor-demo-2"
SEED_LEGACY_TENANT_2_NAME = "Realtor Demo 2"

PERMISSIONS = [
    {"code": "tenant.read", "resource": "tenant", "action": "read", "description": "Xem tenant"},
    {"code": "tenant.update", "resource": "tenant", "action": "update", "description": "Cập nhật tenant"},
    {"code": "user.read", "resource": "user", "action": "read", "description": "Xem user"},
    {"code": "user.create", "resource": "user", "action": "create", "description": "Tạo user"},
    {"code": "user.update", "resource": "user", "action": "update", "description": "Cập nhật user"},
    {"code": "user.delete", "resource": "user", "action": "delete", "description": "Xóa user"},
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
    tenant1 = _get_or_create_tenant(session, SEED_TENANT_SLUG, SEED_LEGACY_TENANT_NAME)
    tenant2 = _get_or_create_tenant(session, SEED_TENANT_2_SLUG, SEED_LEGACY_TENANT_2_NAME)
    
    roles1 = _seed_roles(session, tenant1.id)
    roles2 = _seed_roles(session, tenant2.id)
    
    permissions = _seed_permissions(session)
    
    _seed_role_permissions(session, roles1, permissions)
    _seed_role_permissions(session, roles2, permissions)
    
    _seed_users(session, tenant1.id, tenant2.id, roles1, roles2)
    _seed_epic_2_test_data(session, tenant1.id)
    session.commit()


def clear_database(session: Session) -> None:
    """Delete all application data while keeping schema intact."""
    inspector = inspect(session.bind)
    existing_tables = set(inspector.get_table_names())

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
        table_name = model.__table__.name
        if table_name in existing_tables:
            session.execute(delete(model))
    session.commit()


def _get_or_create_tenant(session: Session, slug: str, name: str) -> Tenant:
    tenant = session.scalar(select(Tenant).where(Tenant.slug == slug))
    if tenant is not None:
        return tenant

    tenant = session.scalar(select(Tenant).where(Tenant.name == name))
    if tenant is not None:
        tenant.slug = slug
        if hasattr(tenant, "logo_url"):
            tenant.logo_url = None
        session.flush()
        return tenant

    tenant = Tenant(name=name, slug=slug, status="active")
    session.add(tenant)
    session.flush()
    return tenant


def _seed_epic_2_test_data(session: Session, tenant_id: int) -> None:
    """Create minimal tenant-scoped records for Epic 2 RBAC / isolation tests."""
    broker = session.scalar(select(User).where(User.email == SEED_BROKER_EMAIL, User.tenant_id == tenant_id))
    tenant_admin = session.scalar(select(User).where(User.email == SEED_TENANT_ADMIN_EMAIL, User.tenant_id == tenant_id))
    if broker is None or tenant_admin is None:
        return

    listing = session.scalar(select(Listing).where(Listing.tenant_id == tenant_id, Listing.title == "Seed Listing A"))
    if listing is None:
        listing = Listing(
            tenant_id=tenant_id,
            created_by=broker.id,
            updated_by=broker.id,
            owner_user_id=broker.id,
            title="Seed Listing A",
            description="Listing mẫu để test RBAC và tenant isolation",
            price=3500000000,
            area=85,
            listing_type="sale",
            property_type="apartment",
            status="active",
            address_text="Quận 1, TP.HCM",
            geo={},
            tags=["epic2", "seed"],
            attributes={"bedrooms": 2, "bathrooms": 2},
            media=[],
            source_type="manual",
            source_ref="seed-listing-a",
            view_count=0,
        )
        session.add(listing)
        session.flush()

    chat_session = session.scalar(select(ChatSession).where(ChatSession.tenant_id == tenant_id, ChatSession.title == "Seed Chat A"))
    seed_client_specs = [
        {
            "full_name": "Seed Client A",
            "phone": "0900001000",
            "email": "client-a@realtor.ai",
            "customer_type": "buyer",
            "goal_type": "buy",
            "status": "new",
            "summary": "Khách mẫu cho test tenant scope và interaction timeline",
            "preference_json": {"districts": ["District 1"], "budget_max": 5000000000},
            "interaction_json": {
                "source": "seed",
                "events": [
                    {
                        "type": "note",
                        "content": "Đã gọi điện lần đầu, khách thích căn hộ 2PN gần trung tâm.",
                        "actor_user_id": broker.id,
                        "tenant_id": tenant_id,
                        "client_id": None,
                        "created_at": "2026-05-17T09:00:00Z",
                        "metadata": {"channel": "phone", "seed": True},
                    },
                    {
                        "type": "follow_up",
                        "content": "Hẹn gọi lại sau 2 ngày để gửi thêm listing phù hợp.",
                        "actor_user_id": broker.id,
                        "tenant_id": tenant_id,
                        "client_id": None,
                        "created_at": "2026-05-17T09:15:00Z",
                        "metadata": {"priority": "medium", "seed": True},
                    },
                ],
                "last_interaction_at": "2026-05-17T09:15:00Z",
                "last_interaction_type": "follow_up",
            },
        },
        {
            "full_name": "Seed Client B",
            "phone": "0900001001",
            "email": "client-b@realtor.ai",
            "customer_type": "seller",
            "goal_type": "sell",
            "status": "qualified",
            "summary": "Khách mẫu thứ hai để test list/pagination",
            "preference_json": {"districts": ["District 7"], "budget_min": 3000000000},
            "interaction_json": {
                "source": "seed",
                "channel": "zalo",
                "events": [
                    {
                        "type": "message",
                        "content": "Khách đã phản hồi qua Zalo và gửi thêm nhu cầu chi tiết.",
                        "actor_user_id": broker.id,
                        "tenant_id": tenant_id,
                        "client_id": None,
                        "created_at": "2026-05-17T10:00:00Z",
                        "metadata": {"channel": "zalo", "seed": True},
                    }
                ],
                "last_interaction_at": "2026-05-17T10:00:00Z",
                "last_interaction_type": "message",
            },
        },
    ]

    seed_clients: list[Client] = []
    existing_clients = {
        client.full_name: client
        for client in session.scalars(select(Client).where(Client.tenant_id == tenant_id)).all()
    }
    for spec in seed_client_specs:
        client = existing_clients.get(spec["full_name"])
        if client is None:
            client = Client(
                tenant_id=tenant_id,
                broker_user_id=broker.id,
                **spec,
            )
            session.add(client)
            session.flush()
        seed_clients.append(client)

    client = seed_clients[0]

    # backfill client_id for embedded interaction events after client row exists
    for seed_client in seed_clients:
        interactions = seed_client.interaction_json or {}
        events = interactions.get("events") or []
        updated_events = []
        changed = False
        for event in events:
            if event.get("client_id") is None:
                event = {**event, "client_id": seed_client.id}
                changed = True
            updated_events.append(event)
        if changed:
            interactions["events"] = updated_events
            seed_client.interaction_json = interactions

    if chat_session is None:
        chat_session = ChatSession(
            tenant_id=tenant_id,
            broker_user_id=broker.id,
            client_id=client.id,
            title="Seed Chat A",
            status="active",
            summary_text={"discussion_summary": "Chat mẫu cho test chat isolation"},
            context_json={"seed": True, "client_interaction_hint": "Use client timeline to see CRM history"},
        )
        session.add(chat_session)
        session.flush()

    search_query = session.scalar(select(SearchQuery).where(SearchQuery.tenant_id == tenant_id, SearchQuery.query_text == "apartments district 1"))
    if search_query is None:
        search_query = SearchQuery(
            tenant_id=tenant_id,
            broker_user_id=broker.id,
            client_id=client.id,
            session_id=chat_session.id,
            query_text="apartments district 1",
            parsed_filters={"property_type": "apartment", "district": "District 1"},
            intent="buy",
        )
        session.add(search_query)
        session.flush()

    if session.scalar(select(SearchFeedback).where(SearchFeedback.tenant_id == tenant_id, SearchFeedback.search_query_id == search_query.id)) is None:
        session.add(
            SearchFeedback(
                tenant_id=tenant_id,
                search_query_id=search_query.id,
                listing_id=listing.id,
                feedback_type="relevant",
            )
        )

    if session.scalar(select(ChatMessage).where(ChatMessage.session_id == chat_session.id, ChatMessage.content == "Xin chào, tôi cần hỗ trợ tìm căn hộ.")) is None:
        session.add(
            ChatMessage(
                session_id=chat_session.id,
                sender_type="user",
                sender_user_id=broker.id,
                message_type="text",
                content="Xin chào, tôi cần hỗ trợ tìm căn hộ.",
                meta_data={"seed": True},
            )
        )

    if session.scalar(select(ActivityLog).where(ActivityLog.tenant_id == tenant_id, ActivityLog.action == "client.note_added")) is None:
        session.add(
            ActivityLog(
                tenant_id=tenant_id,
                user_id=broker.id,
                action="client.note_added",
                resource_type="client",
                resource_id=client.id,
                meta_data={
                    "seed": True,
                    "note": "Đã gọi điện lần đầu, khách thích căn hộ 2PN gần trung tâm.",
                },
            )
        )


def _seed_roles(session: Session, tenant_id: int) -> dict[str, Role]:
    existing_roles = list(session.scalars(select(Role).where(or_(Role.tenant_id.is_(None), Role.tenant_id == tenant_id))).all())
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
            "user.read",
            "user.create",
            "user.update",
            "user.delete",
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
            "client.delete",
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
    session.flush()


def _seed_users(
    session: Session,
    tenant1_id: int,
    tenant2_id: int,
    roles1: dict[str, Role],
    roles2: dict[str, Role],
) -> None:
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
            "role_id": roles1["SUPER_ADMIN"].id,
        },
        {
            "tenant_id": tenant1_id,
            "email": SEED_TENANT_ADMIN_EMAIL,
            "phone": "0900000001",
            "full_name": "Tenant Admin 1",
            "password_hash": password_hash,
            "status": "active",
            "role_id": roles1["TENANT_ADMIN"].id,
        },
        {
            "tenant_id": tenant2_id,
            "email": SEED_TENANT_ADMIN_2_EMAIL,
            "phone": "0900000003",
            "full_name": "Tenant Admin 2",
            "password_hash": password_hash,
            "status": "active",
            "role_id": roles2["TENANT_ADMIN"].id,
        },
        {
            "tenant_id": tenant1_id,
            "email": SEED_BROKER_EMAIL,
            "phone": "0900000002",
            "full_name": "Broker A",
            "password_hash": password_hash,
            "status": "active",
            "role_id": roles1["BROKER"].id,
        },
    ]

    for spec in seed_users:
        if spec["email"] not in existing_emails:
            session.add(User(**spec))
            existing_emails.add(spec["email"])
    session.flush()
