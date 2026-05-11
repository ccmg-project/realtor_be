"""Repositories package.

DAO pattern — mọi thao tác DB đều đi qua các class này.
Thay đổi database chỉ cần sửa trong package này.

Available services:
    UserDatabaseService      — users, roles, tenants
    SessionDatabaseService   — user_sessions, refresh tokens
    PermissionDatabaseService — permissions, role_permissions
    ListingDatabaseService   — listings, import_jobs
    ClientDatabaseService    — clients, client_listings
    ChatDatabaseService      — chat_sessions, chat_messages
    SearchDatabaseService    — search_queries, search_feedback
    AuditDatabaseService     — audit_logs, activity_logs
    AnalyticsDatabaseService — daily_stats, sync_jobs
"""
from app.repositories.analytics_repository import AnalyticsDatabaseService, build_analytics_db
from app.repositories.audit_repository import AuditDatabaseService, build_audit_db
from app.repositories.chat_repository import ChatDatabaseService, build_chat_db
from app.repositories.client_repository import ClientDatabaseService, build_client_db
from app.repositories.listing_repository import ListingDatabaseService, build_listing_db
from app.repositories.permission_repository import PermissionDatabaseService, build_permission_db
from app.repositories.session_repository import SessionDatabaseService, build_session_db
from app.repositories.search_repository import SearchDatabaseService, build_search_db
from app.repositories.user_repository import UserDatabaseService, build_user_db

__all__ = [
    "UserDatabaseService",
    "build_user_db",
    "SessionDatabaseService",
    "build_session_db",
    "PermissionDatabaseService",
    "build_permission_db",
    "ListingDatabaseService",
    "build_listing_db",
    "ClientDatabaseService",
    "build_client_db",
    "ChatDatabaseService",
    "build_chat_db",
    "SearchDatabaseService",
    "build_search_db",
    "AuditDatabaseService",
    "build_audit_db",
    "AnalyticsDatabaseService",
    "build_analytics_db",
]
