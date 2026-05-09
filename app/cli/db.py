"""Database bootstrap commands.

Usage examples:
    python -m app.cli.db create-db
    python -m app.cli.db migrate
    python -m app.cli.db seed
    python -m app.cli.db bootstrap
"""
from __future__ import annotations

import argparse
from pathlib import Path

from alembic import command
from alembic.config import Config

from app.core.config import settings
from app.core.database import Base, engine, get_session
from app.seeds.initial import seed_dev_database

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


def run_seed() -> None:
    with get_session() as session:
        seed_dev_database(session)


def bootstrap() -> None:
    create_db()
    run_migrations()
    run_seed()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Database bootstrap commands")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("create-db", help="Create database tables from ORM metadata")
    subparsers.add_parser("migrate", help="Run Alembic migrations")
    subparsers.add_parser("seed", help="Seed initial dev data")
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
    elif args.command == "bootstrap":
        bootstrap()


if __name__ == "__main__":
    main()
