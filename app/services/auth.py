"""Authentication and password reset service for MVP."""
from __future__ import annotations

import time

from app.core.logger import logger
from app.repositories.permission_repository import PermissionDatabaseService
from app.repositories.password_reset_repository import PasswordResetDatabaseService
from app.repositories.session_repository import SessionDatabaseService
from app.repositories.user_repository import UserDatabaseService
from app.schemas.auth import AuthUserOut, LoginResponse, RegisterResponse, TokenPair
from app.schemas.password_reset import ChangePasswordResponse, ForgotPasswordResponse, ResetPasswordResponse
from app.security.auth import create_token_pair, decode_access_token, decode_refresh_token
from app.security.exceptions import AuthenticationError
from app.security.passwords import hash_password, normalize_email, verify_password
from app.services.mail import MailService


class AuthService:
    def __init__(
        self,
        user_db: UserDatabaseService,
        session_db: SessionDatabaseService | None = None,
        password_reset_db: PasswordResetDatabaseService | None = None,
        mail_service: MailService | None = None,
        permission_db: PermissionDatabaseService | None = None,
    ):
        self.user_db = user_db
        self.session_db = session_db
        self.password_reset_db = password_reset_db
        self.mail_service = mail_service or MailService()
        self.permission_db = permission_db or PermissionDatabaseService(user_db.session)

    def _build_auth_user_out(self, user) -> AuthUserOut:
        permissions = []
        if user.role_id:
            permissions = [
                {"code": p.code, "resource": p.resource, "action": p.action}
                for p in self.permission_db.list_for_role(user.role_id)
            ]
        return AuthUserOut(
            id=user.id,
            tenant_id=user.tenant_id,
            email=user.email,
            full_name=user.full_name,
            role_code=user.role.code if user.role else None,
            status=user.status,
            permissions=permissions,
        )

    def register(self, email: str, password: str, full_name: str) -> RegisterResponse:
        normalized_email = normalize_email(email)
        t0 = time.perf_counter()
        logger.info("[AuthService] Registering user: %s", normalized_email)
        if self.user_db.find_by_email(normalized_email) is not None:
            logger.warning("[AuthService] Registration failed: Email %s already exists", normalized_email)
            raise AuthenticationError("Email already exists")

        user = self.user_db.create_user(
            email=normalized_email,
            password_hash=hash_password(password),
            full_name=full_name.strip(),
            status="active",
        )
        self.user_db.commit()
        self.user_db.refresh(user)
        logger.info("[AuthService] Registered user: %s (id: %s) in %.3fs", normalized_email, user.id, time.perf_counter() - t0)
        return RegisterResponse(user=self._build_auth_user_out(user))

    def login(self, email: str, password: str) -> LoginResponse:
        normalized_email = normalize_email(email)
        t0 = time.perf_counter()
        logger.info("[AuthService] Login attempt for user: %s", normalized_email)
        user = self.user_db.find_by_email(normalized_email)
        if user is None or user.status != "active":
            logger.warning("[AuthService] Login failed: User %s not found or not active", normalized_email)
            raise AuthenticationError("Invalid credentials or inactive user")

        if not verify_password(password, user.password_hash):
            logger.warning("[AuthService] Login failed: Incorrect password for user %s", normalized_email)
            raise AuthenticationError("Invalid credentials or inactive user")

        payload = {"sub": str(user.id), "tenant_id": str(user.tenant_id or "")}
        token_pair = create_token_pair(payload)
        session_db = self._require_session_db()
        session_db.create_session(user, token_pair.refresh_token)
        session_db.commit()
        logger.info("[AuthService] Login successful for user: %s (id: %s) in %.3fs", normalized_email, user.id, time.perf_counter() - t0)
        return LoginResponse(
            user=self._build_auth_user_out(user),
            tokens=TokenPair(
                access_token=token_pair.access_token,
                refresh_token=token_pair.refresh_token,
                token_type="bearer",
                expires_in=3600,
            ),
        )

    def refresh(self, refresh_token: str) -> LoginResponse:
        t0 = time.perf_counter()
        logger.info("[AuthService] Token refresh attempt")
        session_db = self._require_session_db()
        user = session_db.get_user_by_refresh_token(refresh_token)
        if user is None or user.status != "active":
            logger.warning("[AuthService] Token refresh failed: Invalid refresh token or inactive user")
            raise AuthenticationError("Link đặt lại mật khẩu đã hết hạn hoặc đã được dùng, vui lòng yêu cầu gửi lại email mới.")

        session_db.revoke(refresh_token)
        payload = {"sub": str(user.id), "tenant_id": str(user.tenant_id or "")}
        token_pair = create_token_pair(payload)
        session_db.create_session(user, token_pair.refresh_token)
        session_db.commit()
        logger.info("[AuthService] Token refresh successful for user id %s in %.3fs", user.id, time.perf_counter() - t0)
        return LoginResponse(
            user=self._build_auth_user_out(user),
            tokens=TokenPair(
                access_token=token_pair.access_token,
                refresh_token=token_pair.refresh_token,
                token_type="bearer",
                expires_in=3600,
            ),
        )

    def logout(self, refresh_token: str) -> None:
        logger.info("[AuthService] Logging out and revoking refresh token")
        self._require_session_db().revoke(refresh_token)

    def forgot_password(self, email: str) -> ForgotPasswordResponse:
        normalized_email = normalize_email(email)
        t0 = time.perf_counter()
        logger.info("[AuthService] Forgot password request for %s", normalized_email)
        user = self.user_db.find_by_email(normalized_email)
        if user is None or user.status != "active":
            logger.warning("[AuthService] Forgot password request: User %s not found or not active", normalized_email)
            return ForgotPasswordResponse()

        from app.core.config import settings

        reset_db = self._require_password_reset_db()
        reset_db.revoke_active_for_user(user.id)
        _, raw_token = reset_db.create_token(
            user,
            expires_minutes=settings.password_reset_token_expire_minutes,
        )
        reset_db.commit()
        reset_link = f"{self.mail_service_base_url()}/reset-password?token={raw_token}"
        try:
            self.mail_service.send_reset_password_email(
                user.email,
                reset_link,
                expires_minutes=settings.password_reset_token_expire_minutes,
            )
        except Exception as mail_err:  # pragma: no cover
            logger.warning(
                "[AuthService] Failed to send reset email to %s: %s",
                normalized_email,
                mail_err,
            )
        logger.info("[AuthService] Forgot password token generated and email sent to %s in %.3fs", normalized_email, time.perf_counter() - t0)
        return ForgotPasswordResponse()

    def reset_password(self, token: str, new_password: str) -> ResetPasswordResponse:
        t0 = time.perf_counter()
        logger.info("[AuthService] Reset password request with token")
        reset_db = self._require_password_reset_db()
        token_row = reset_db.find_active_by_token(token)
        if token_row is None:
            logger.warning("[AuthService] Reset password failed: Token not found or expired")
            raise AuthenticationError("Link đặt lại mật khẩu đã hết hạn hoặc đã được dùng, vui lòng yêu cầu gửi lại email mới.")

        user = self.user_db.find_by_id(token_row.user_id)
        if user is None or user.status != "active":
            logger.warning("[AuthService] Reset password failed: User %s not found or inactive", token_row.user_id if token_row else "unknown")
            raise AuthenticationError("Invalid or expired token")

        user.password_hash = hash_password(new_password)
        token_row.used_at = reset_db.now()
        if self.session_db is not None:
            self.session_db.revoke_all_for_user(user.id)
        reset_db.commit()
        logger.info("[AuthService] Reset password successful for user id %s in %.3fs", user.id, time.perf_counter() - t0)
        return ResetPasswordResponse()

    def change_password(self, user, current_password: str, new_password: str) -> ChangePasswordResponse:
        """Allow an authenticated user to change their own password.

        Verifies the current password, sets the new hash, and revokes all
        existing sessions so other devices are forced to re-login.
        """
        logger.info("[AuthService] Change password request for user id %s", user.id)
        if not verify_password(current_password, user.password_hash):
            raise AuthenticationError("Current password is incorrect")

        user.password_hash = hash_password(new_password)
        if self.session_db is not None:
            self.session_db.revoke_all_for_user(user.id)
        self.user_db.commit()
        logger.info("[AuthService] Password changed successfully for user id %s", user.id)
        return ChangePasswordResponse()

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

    def _require_password_reset_db(self) -> PasswordResetDatabaseService:
        if self.password_reset_db is None:
            raise RuntimeError("PasswordResetDatabaseService is required for this operation")
        return self.password_reset_db

    def mail_service_base_url(self) -> str:
        from app.core.config import settings

        return settings.reset_password_base_url.rstrip("/")


def build_dev_password_hash(password: str) -> str:
    return hash_password(password)
