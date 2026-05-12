"""Policy domain DAO — policies."""
from __future__ import annotations

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import DatabaseService, get_db
from app.models.policy import Policy


class PolicyDatabaseService(DatabaseService):
    """Database helper for policy rules."""

    def list_applicable(self, *, tenant_id: int | None, resource: str, action: str) -> list[Policy]:
        stmt = (
            select(Policy)
            .where(
                Policy.deleted_at.is_(None),
                Policy.resource == resource,
            )
            .where((Policy.tenant_id == tenant_id) | (Policy.tenant_id.is_(None)))
        )
        policies = list(self.session.scalars(stmt).all())
        return [policy for policy in policies if action in (policy.actions or [])]



def build_policy_db(session: Session = Depends(get_db)) -> PolicyDatabaseService:
    return PolicyDatabaseService(session)
