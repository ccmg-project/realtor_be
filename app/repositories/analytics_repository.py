"""Analytics domain DAO — daily_stats, sync_jobs."""
from __future__ import annotations

import datetime as dt

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.base import DatabaseService, get_db
from app.models.analytics import DailyStats, SyncJob


class AnalyticsDatabaseService(DatabaseService):
    """Thao tác DB cho domain: daily_stats, sync_jobs."""

    def upsert_stat(
        self,
        tenant_id: int,
        metric_key: str,
        metric_value: float,
        stat_date: dt.date | None = None,
        dimension: dict | None = None,
    ) -> DailyStats:
        today = stat_date or dt.date.today()
        stmt = select(DailyStats).where(
            DailyStats.tenant_id == tenant_id,
            DailyStats.stat_date == today,
            DailyStats.metric_key == metric_key,
        ).limit(1)
        existing = self.session.scalars(stmt).first()
        if existing:
            existing.metric_value = metric_value
            if dimension is not None:
                existing.dimension_json = dimension
            self.flush()
            return existing

        stat = DailyStats(
            tenant_id=tenant_id,
            stat_date=today,
            metric_key=metric_key,
            metric_value=metric_value,
            dimension_json=dimension or {},
        )
        return self.create(stat)

    def get_stats(
        self,
        tenant_id: int,
        metric_key: str,
        date_from: dt.date,
        date_to: dt.date,
    ) -> list[DailyStats]:
        stmt = (
            select(DailyStats)
            .where(
                DailyStats.tenant_id == tenant_id,
                DailyStats.metric_key == metric_key,
                DailyStats.stat_date >= date_from,
                DailyStats.stat_date <= date_to,
            )
            .order_by(DailyStats.stat_date)
        )
        return list(self.session.scalars(stmt).all())

    # --- Sync jobs ---

    def find_sync_job(self, job_id: int) -> SyncJob | None:
        return self.session.get(SyncJob, job_id)

    def list_sync_jobs(
        self,
        tenant_id: int,
        status: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[SyncJob]:
        stmt = select(SyncJob).where(SyncJob.tenant_id == tenant_id)
        if status:
            stmt = stmt.where(SyncJob.status == status)
        stmt = stmt.order_by(SyncJob.created_at.desc()).offset(offset).limit(limit)
        return list(self.session.scalars(stmt).all())


def build_analytics_db(session: Session = Depends(get_db)) -> AnalyticsDatabaseService:
    return AnalyticsDatabaseService(session)
