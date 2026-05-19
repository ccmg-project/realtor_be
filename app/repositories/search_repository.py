"""Search domain DAO — search_queries, search_feedback."""
from __future__ import annotations

from fastapi import Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.service import DatabaseService
from app.database.session import get_db
from app.models.search import SearchFeedback, SearchQuery
from app.security.tenant import scope_to_tenant


class SearchDatabaseService(DatabaseService):
    """Thao tác DB cho domain: search_queries, search_feedback."""

    def save_query(
        self,
        tenant_id: int,
        broker_user_id: int,
        query_text: str,
        parsed_filters: dict,
        intent: str | None = None,
        client_id: int | None = None,
        session_id: int | None = None,
    ) -> SearchQuery:
        query = SearchQuery(
            tenant_id=tenant_id,
            broker_user_id=broker_user_id,
            client_id=client_id,
            session_id=session_id,
            query_text=query_text,
            parsed_filters=parsed_filters,
            intent=intent,
        )
        return self.create(query)

    def list_by_broker(
        self,
        broker_user_id: int,
        tenant_id: int,
        limit: int = 50,
        offset: int = 0,
    ) -> list[SearchQuery]:
        stmt = select(SearchQuery).where(SearchQuery.broker_user_id == broker_user_id)
        stmt = scope_to_tenant(stmt, SearchQuery, tenant_id)
        stmt = stmt.order_by(SearchQuery.created_at.desc()).offset(offset).limit(limit)
        return list(self.session.scalars(stmt).all())

    def save_feedback(
        self,
        tenant_id: int,
        search_query_id: int,
        feedback_type: str,
        listing_id: int | None = None,
    ) -> SearchFeedback:
        feedback = SearchFeedback(
            tenant_id=tenant_id,
            search_query_id=search_query_id,
            listing_id=listing_id,
            feedback_type=feedback_type,
        )
        return self.create(feedback)

    def list_by_broker_paginated(
        self,
        broker_user_id: int,
        tenant_id: int,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[SearchQuery], int]:
        stmt = select(SearchQuery).where(SearchQuery.broker_user_id == broker_user_id)
        stmt = scope_to_tenant(stmt, SearchQuery, tenant_id)
        total = self.session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        stmt = stmt.order_by(SearchQuery.created_at.desc()).offset(offset).limit(limit)
        return list(self.session.scalars(stmt).all()), int(total)


def build_search_db(session: Session = Depends(get_db)) -> SearchDatabaseService:
    return SearchDatabaseService(session)
