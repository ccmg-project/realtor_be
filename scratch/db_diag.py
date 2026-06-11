from app.database import get_session
from app.models.user import Tenant, User, Role
from app.models.client import Client
from app.models.listing import Listing
from sqlalchemy import select

with get_session() as session:
    tenants = session.scalars(select(Tenant)).all()
    print("=== TENANTS ===")
    for t in tenants:
        print(f"Tenant: ID={t.id}, Slug={t.slug}, Name={t.name}")

    users = session.scalars(select(User)).all()
    print("\n=== USERS ===")
    for u in users:
        print(f"User: ID={u.id}, Email={u.email}, TenantID={u.tenant_id}, RoleID={u.role_id}")

    roles = session.scalars(select(Role)).all()
    print("\n=== ROLES ===")
    for r in roles:
        print(f"Role: ID={r.id}, Code={r.code}, TenantID={r.tenant_id}")

    clients = session.scalars(select(Client)).all()
    print("\n=== CLIENTS ===")
    for c in clients:
        print(f"Client: ID={c.id}, Name={c.full_name}, TenantID={c.tenant_id}")

    listings = session.scalars(select(Listing)).all()
    print("\n=== LISTINGS ===")
    for l in listings:
        print(f"Listing: ID={l.id}, Title={l.title}, TenantID={l.tenant_id}")
