"""Authentication service for MVP login flow."""
from __future__ import annotations

from app.core.security import (
    AuthenticationError,
    create_token_pair,
    decode_access_token,
    decode_refresh_token,
    hash_password,
    normalize_email,
    verify_password,
)
from app.repositories.session_repository import SessionDatabaseService
from app.repositories.user_repository import UserDatabaseService
from app.schemas.auth import AuthUserOut, LoginResponse, TokenPair


class AuthService:
    def __init__(self, user_db: UserDatabaseService, session_db: SessionDatabaseService | None = None):
        self.user_db = user_db
        # session_db có thể None khi chỉ cần current_user_from_access_token
        self.session_db = session_db

    def login(self, email: str, password: str) -> LoginResponse:
        normalized_email = normalize_email(email)
        user = self.user_db.find_by_email(normalized_email)
        if user is None or user.status != "active":
            raise AuthenticationError("Invalid credentials or inactive user")

        if not verify_password(password, user.password_hash):
            raise AuthenticationError("Invalid credentials or inactive user")

        payload = {"sub": str(user.id), "tenant_id": str(user.tenant_id or "")}
        token_pair = create_token_pair(payload)
        self._require_session_db().create_session(user, token_pair.refresh_token)
        return LoginResponse(
            user=AuthUserOut(
                id=user.id,
                tenant_id=user.tenant_id,
                email=user.email,
                full_name=user.full_name,
                role_code=user.role.code if user.role else None,
                status=user.status,
            ),
            tokens=TokenPair(
                access_token=token_pair.access_token,
                refresh_token=token_pair.refresh_token,
                token_type="bearer",
                expires_in=3600,
            ),
        )

    def refresh(self, refresh_token: str) -> LoginResponse:
        session_db = self._require_session_db()
        user = session_db.get_user_by_refresh_token(refresh_token)
        if user is None or user.status != "active":
            raise AuthenticationError("Invalid or expired token")

        session_db.revoke(refresh_token)
        payload = {"sub": str(user.id), "tenant_id": str(user.tenant_id or "")}
        token_pair = create_token_pair(payload)
        session_db.create_session(user, token_pair.refresh_token)
        return LoginResponse(
            user=AuthUserOut(
                id=user.id,
                tenant_id=user.tenant_id,
                email=user.email,
                full_name=user.full_name,
                role_code=user.role.code if user.role else None,
                status=user.status,
            ),
            tokens=TokenPair(
                access_token=token_pair.access_token,
                refresh_token=token_pair.refresh_token,
                token_type="bearer",
                expires_in=3600,
            ),
        )

    def logout(self, refresh_token: str) -> None:
        self._require_session_db().revoke(refresh_token)

    def current_user_from_access_token(self, access_token: str):
        payload = decode_access_token(access_token)
        user_id = payload.get("sub")
        if not user_id:
            raise AuthenticationError("Invalid or expired token")

        user = self.user_db.find_by_id(int(user_id))
        if user is None:
            raise AuthenticationError("Invalid or expired token")
        return user

    def user_from_refresh_token(self, refresh_token: str):
        payload = decode_refresh_token(refresh_token)
        user_id = payload.get("sub")
        if not user_id:
            raise AuthenticationError("Invalid or expired token")

        user = self.user_db.find_by_id(int(user_id))
        if user is None:
            raise AuthenticationError("Invalid or expired token")
        return user

    def _require_session_db(self) -> SessionDatabaseService:
        if self.session_db is None:
            raise RuntimeError("SessionDatabaseService is required for this operation")
        return self.session_db


def build_dev_password_hash(password: str) -> str:
    return hash_password(password)
