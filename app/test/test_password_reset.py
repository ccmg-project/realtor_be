from __future__ import annotations

import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.models.user import User
from app.repositories.password_reset_repository import PasswordResetDatabaseService
from app.security.passwords import hash_password
from app.services.auth import AuthService


@pytest.fixture()
def user(db_session):
    user = User(
        email="tester@example.com",
        full_name="Tester",
        password_hash=hash_password("Password123!"),
        status="active",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def reset_db(db_session):
    return PasswordResetDatabaseService(db_session)


@pytest.fixture()
def auth_service(db_session, user):
    return AuthService(db_session=db_session, user_db=PasswordResetDatabaseService(db_session), password_reset_db=PasswordResetDatabaseService(db_session))


def test_requesting_second_reset_invalidates_first_token(db_session, user, reset_db):
    first_row, first_token = reset_db.create_token(user, expires_minutes=30)
    reset_db.commit()

    revoked = reset_db.revoke_active_for_user(user.id)
    second_row, second_token = reset_db.create_token(user, expires_minutes=30)
    reset_db.commit()

    assert revoked == 1
    assert reset_db.find_active_by_token(first_token) is None
    assert reset_db.find_active_by_token(second_token) is not None
    assert second_row.used_at is None
    assert first_row.used_at is not None


def test_reset_password_rejects_revoked_token(db_session, user, reset_db):
    _, first_token = reset_db.create_token(user, expires_minutes=30)
    reset_db.commit()
    reset_db.revoke_active_for_user(user.id)
    reset_db.commit()

    service = AuthService(user_db=reset_db, password_reset_db=reset_db)

    with pytest.raises(HTTPException) as exc:
        service.reset_password(first_token, "NewPassword123!")

    assert exc.value.status_code == 401
    assert "đã hết hạn hoặc đã được dùng" in str(exc.value.detail)


def test_reset_token_expiry_compare_is_timezone_safe(db_session, user, reset_db):
    token_row, raw_token = reset_db.create_token(user, expires_minutes=1)
    reset_db.commit()

    assert token_row.expires_at.tzinfo is None
    assert reset_db.find_active_by_token(raw_token) is not None
