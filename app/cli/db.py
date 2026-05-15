"""Database bootstrap commands.

Usage examples:
    python -m app.cli.db create-db
    python -m app.cli.db migrate
    python -m app.cli.db seed
    python -m app.cli.db seed-info
    python -m app.cli.db reset-db
    python -m app.cli.db bootstrap
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.core.config import settings
from app.database import Base, engine, get_session
from app.models import (
    ActivityLog,
    AuditLog,
    ChatMessage,
    ChatSession,
    Client,
    ClientListing,
    DailyStats,
    ImportJob,
    Listing,
    Permission,
    PasswordResetToken,
    Role,
    RolePermission,
    SearchFeedback,
    SearchQuery,
    SyncJob,
    Tenant,
    User,
    UserSession,
)
from app.seeds.initial import (
    SEED_ADMIN_EMAIL,
    SEED_BROKER_EMAIL,
    SEED_PASSWORD,
    SEED_TENANT_ADMIN_EMAIL,
    seed_dev_database,
)


ROOT_DIR = Path(__file__).resolve().parents[2]
ALEMBIC_INI = ROOT_DIR / "alembic.ini"


def get_alembic_config() -> Config:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", settings.database_url)
    return config


def create_db() -> None:
    Base.metadata.create_all(bind=engine)


def run_migrations() -> None:
    alembic_config = get_alembic_config()
    command.upgrade(alembic_config, "head")


def stamp_head_if_schema_already_exists() -> bool:
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())

    if "tenants" in existing_tables and "alembic_version" not in existing_tables:
        with engine.begin() as connection:
            connection.execute(text("CREATE TABLE IF NOT EXISTS alembic_version (version_num VARCHAR(32) NOT NULL)"))
            connection.execute(text("DELETE FROM alembic_version"))
            connection.execute(text("INSERT INTO alembic_version (version_num) VALUES (:version_num)"), {"version_num": "0001_initial"})
        return True

    return False


def run_seed() -> None:
    with get_session() as session:
        seed_dev_database(session)


def seed_info() -> None:
    print("Seed users:")
    print(f"- {SEED_ADMIN_EMAIL} (super admin)")
    print(f"- {SEED_TENANT_ADMIN_EMAIL} (tenant admin)")
    print(f"- {SEED_BROKER_EMAIL} (broker)")
    print(f"Default password: {SEED_PASSWORD}")


def run_reset_db() -> None:
    """Delete all data from the database and seed it again."""
    # Rebuild the schema from the current ORM metadata so reset-db works even
    # when the database was created from an older revision missing columns.
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with get_session() as session:
        seed_dev_database(session)


def bootstrap() -> None:
    # If the database was already initialized manually, mark the first Alembic
    # revision as applied so we don't try to create existing tables again.
    stamp_head_if_schema_already_exists()
    run_migrations()
    run_seed()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Database bootstrap commands")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("create-db", help="Create database tables from ORM metadata")
    subparsers.add_parser("migrate", help="Run Alembic migrations")
    subparsers.add_parser("seed", help="Seed initial dev data")
    subparsers.add_parser("seed-info", help="Show default dev seed credentials")
    subparsers.add_parser("reset-db", help="Delete all app data and seed again")
    subparsers.add_parser("bootstrap", help="Create db, migrate, then seed")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "create-db":
        create_db()
    elif args.command == "migrate":
        run_migrations()
    elif args.command == "seed":
        run_seed()
    elif args.command == "seed-info":
        seed_info()
    elif args.command == "reset-db":
        run_reset_db()
    elif args.command == "bootstrap":
        bootstrap()


if __name__ == "__main__":
    main()
