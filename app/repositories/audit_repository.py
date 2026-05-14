"""Audit domain DAO — audit_logs, activity_logs."""
from __future__ import annotations

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.base import DatabaseService, get_db
from app.models.audit import ActivityLog, AuditLog


class AuditDatabaseService(DatabaseService):
    """Thao tác DB cho domain: audit_logs, activity_logs."""

    def log_action(
        self,
        action: str,
        resource_type: str,
        resource_id: int | None = None,
        tenant_id: int | None = None,
        actor_user_id: int | None = None,
        before: dict | None = None,
        after: dict | None = None,
    ) -> AuditLog:
        log = AuditLog(
            tenant_id=tenant_id,
            actor_user_id=actor_user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            before_json=before or {},
            after_json=after or {},
        )
        return self.create(log)

    def list_audit_logs(
        self,
        tenant_id: int,
        resource_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[AuditLog]:
        stmt = select(AuditLog).where(AuditLog.tenant_id == tenant_id)
        if resource_type:
            stmt = stmt.where(AuditLog.resource_type == resource_type)
        stmt = stmt.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit)
        return list(self.session.scalars(stmt).all())

    def log_activity(
        self,
        action: str,
        resource_type: str,
        resource_id: int | None = None,
        tenant_id: int | None = None,
        user_id: int | None = None,
        meta: dict | None = None,
    ) -> ActivityLog:
        log = ActivityLog(
            tenant_id=tenant_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            meta_json=meta or {},
        )
        return self.create(log)


def build_audit_db(session: Session = Depends(get_db)) -> AuditDatabaseService:
    return AuditDatabaseService(session)
