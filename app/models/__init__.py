"""ORM models package — one module per domain.

Import convention:
    from app.models.user import User, Tenant, Role, UserSession
    from app.models.listing import Listing, ImportJob
    from app.models.client import Client, ClientListing
    from app.models.chat import ChatSession, ChatMessage
    from app.models.search import SearchQuery, SearchFeedback
    from app.models.audit import AuditLog, ActivityLog
    from app.models.analytics import DailyStats, SyncJob
    """
from app.models.analytics import DailyStats, SyncJob
from app.models.audit import ActivityLog, AuditLog
from app.models.chat import ChatMessage, ChatSession
from app.models.client import Client, ClientListing
from app.models.listing import ImportJob, Listing
from app.models.password_reset import PasswordResetToken
from app.models.search import SearchFeedback, SearchQuery
from app.models.user import Permission, Role, RolePermission, Tenant, User, UserSession

__all__ = [
    # user domain
    "Tenant",
    "Role",
    "User",
    "UserSession",
    "Permission",
    "RolePermission",
    # policy domain
    # listing domain
    "Listing",
    "ImportJob",
    # password reset domain
    "PasswordResetToken",
    # client domain
    "Client",
    "ClientListing",
    # chat domain
    "ChatSession",
    "ChatMessage",
    # search domain
    "SearchQuery",
    "SearchFeedback",
    # audit domain
    "AuditLog",
    "ActivityLog",
    # analytics domain
    "DailyStats",
    "SyncJob",
]
