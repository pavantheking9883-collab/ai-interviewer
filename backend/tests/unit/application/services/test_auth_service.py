"""
Unit tests for AuthService

Uses unittest.mock to isolate from real database / JWT / bcrypt.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4
from datetime import datetime, timezone

from app.application.dtos.auth_dtos import (
    RegisterRequest,
    LoginRequest,
    RefreshTokenRequest,
    ChangePasswordRequest,
)
from app.application.common.exceptions import (
    ConflictException,
    UnauthorizedException,
    ValidationException,
    NotFoundException,
)
from app.application.services.implementations.auth_service import AuthService
from app.domain.entities.user import User
from app.domain.value_objects.email import Email
from app.domain.value_objects.password import Password
from app.domain.value_objects.user_role import UserRole


# ------------------------------------------------------------------ #
# Fixtures
# ------------------------------------------------------------------ #

def _make_user(
    is_active: bool = True,
    is_verified: bool = False,
    password_hash: str = "$2b$12$fakehash",
) -> User:
    """Build a minimal User entity stub."""
    user = MagicMock(spec=User)
    user.id = uuid4()
    user.email = Email(value="test@example.com")
    user.full_name = "Test User"
    user.role = UserRole.CANDIDATE
    user.is_active = is_active
    user.is_verified = is_verified
    user.password = Password(value=password_hash, is_hashed=True)
    user.created_at = datetime.now(tz=timezone.utc)
    user.updated_at = datetime.now(tz=timezone.utc)
    user.last_login_at = None
    user.collect_events = MagicMock(return_value=[])
    user.record_login = MagicMock()
    user.verify_email = MagicMock()
    user.change_password = MagicMock()
    return user


def _make_uow(user: User | None = None):
    """Build a Unit of Work mock with user repository."""
    uow = AsyncMock()
    uow.__aenter__ = AsyncMock(return_value=uow)
    uow.__aexit__ = AsyncMock(return_value=None)
    uow.users = AsyncMock()
    uow.users.find_by_email = AsyncMock(return_value=user)
    uow.users.get = AsyncMock(return_value=user)
    uow.users.add = AsyncMock()
    uow.users.update = AsyncMock()
    uow.flush = AsyncMock()
    return uow


def _make_service(uow, user: User | None = None, password_match: bool = True):
    """Build AuthService with mocked dependencies."""
    dispatcher = AsyncMock()
    dispatcher.dispatch_many = AsyncMock()

    jwt = MagicMock()
    jwt.create_access_token = MagicMock(return_value=("access_tok", 3600))
    jwt.create_refresh_token = MagicMock(return_value="refresh_tok")
    jwt.create_email_verification_token = MagicMock(return_value="email_tok")
    jwt.create_password_reset_token = MagicMock(return_value="reset_tok")
    jwt.validate_access_token = MagicMock(
        return_value=user.id if user else uuid4()
    )
    jwt.validate_refresh_token = MagicMock(
        return_value=user.id if user else uuid4()
    )
    jwt.validate_email_verification_token = MagicMock(
        return_value=user.id if user else uuid4()
    )
    jwt.validate_password_reset_token = MagicMock(
        return_value=user.id if user else uuid4()
    )

    hasher = MagicMock()
    hasher.hash_password = MagicMock(return_value="$2b$12$newhash")
    hasher.verify_password = MagicMock(return_value=password_match)

    return AuthService(
        uow=uow,
        event_dispatcher=dispatcher,
        jwt_handler=jwt,
        password_hasher=hasher,
    )


# ------------------------------------------------------------------ #
# register()
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_register_success():
    """Registering a new user returns AuthUserResponse."""
    uow = _make_uow(user=None)   # email not found → new user
    svc = _make_service(uow)

    with patch(
        "app.application.services.implementations.auth_service.User.create",
        return_value=_make_user(),
    ):
        result = await svc.register(
            RegisterRequest(
                email="new@example.com",
                password="Secret1@pass",
                full_name="New User",
            )
        )

    assert result.email == "test@example.com"  # from mock user
    uow.users.add.assert_awaited_once()


@pytest.mark.asyncio
async def test_register_duplicate_email_raises_conflict():
    """Registering an existing email raises ConflictException."""
    existing = _make_user()
    uow = _make_uow(user=existing)
    svc = _make_service(uow, user=existing)

    with pytest.raises(ConflictException):
        await svc.register(
            RegisterRequest(
                email="test@example.com",
                password="Secret1@pass",
                full_name="Dup User",
            )
        )


# ------------------------------------------------------------------ #
# login()
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_login_success():
    """Valid credentials returns TokenResponse."""
    user = _make_user(is_active=True)
    uow = _make_uow(user=user)
    svc = _make_service(uow, user=user, password_match=True)

    result = await svc.login(
        LoginRequest(email="test@example.com", password="Secret1@pass")
    )

    assert result.access_token == "access_tok"
    assert result.refresh_token == "refresh_tok"
    assert result.user_id == user.id


@pytest.mark.asyncio
async def test_login_wrong_password_raises_unauthorized():
    """Wrong password raises UnauthorizedException."""
    user = _make_user(is_active=True)
    uow = _make_uow(user=user)
    svc = _make_service(uow, user=user, password_match=False)

    with pytest.raises(UnauthorizedException):
        await svc.login(
            LoginRequest(email="test@example.com", password="WrongPass1!")
        )


@pytest.mark.asyncio
async def test_login_unknown_email_raises_unauthorized():
    """Unknown email raises UnauthorizedException (no email disclosure)."""
    uow = _make_uow(user=None)
    svc = _make_service(uow)

    with pytest.raises(UnauthorizedException):
        await svc.login(
            LoginRequest(email="nobody@example.com", password="Secret1@pass")
        )


@pytest.mark.asyncio
async def test_login_deactivated_user_raises_unauthorized():
    """Deactivated account raises UnauthorizedException."""
    user = _make_user(is_active=False)
    uow = _make_uow(user=user)
    svc = _make_service(uow, user=user, password_match=True)

    with pytest.raises(UnauthorizedException):
        await svc.login(
            LoginRequest(email="test@example.com", password="Secret1@pass")
        )


# ------------------------------------------------------------------ #
# refresh_token()
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_refresh_token_success():
    """Valid refresh token returns new token pair."""
    user = _make_user(is_active=True)
    uow = _make_uow(user=user)
    svc = _make_service(uow, user=user)

    result = await svc.refresh_token(
        RefreshTokenRequest(refresh_token="valid_refresh")
    )

    assert result.access_token == "access_tok"


@pytest.mark.asyncio
async def test_refresh_token_deactivated_user_raises_unauthorized():
    """Refresh token for deactivated user raises UnauthorizedException."""
    user = _make_user(is_active=False)
    uow = _make_uow(user=user)
    svc = _make_service(uow, user=user)

    with pytest.raises(UnauthorizedException):
        await svc.refresh_token(RefreshTokenRequest(refresh_token="some_token"))


# ------------------------------------------------------------------ #
# change_password()
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_change_password_success():
    """Correct current password allows change."""
    user = _make_user()
    uow = _make_uow(user=user)
    svc = _make_service(uow, user=user, password_match=True)

    await svc.change_password(
        user.id,
        ChangePasswordRequest(
            current_password="OldPass1!",
            new_password="NewPass2@",
        ),
    )

    uow.users.update.assert_awaited_once()


@pytest.mark.asyncio
async def test_change_password_wrong_current_raises_validation():
    """Wrong current password raises ValidationException."""
    user = _make_user()
    uow = _make_uow(user=user)
    svc = _make_service(uow, user=user, password_match=False)

    with pytest.raises(ValidationException):
        await svc.change_password(
            user.id,
            ChangePasswordRequest(
                current_password="WrongOld1!",
                new_password="NewPass2@",
            ),
        )


# ------------------------------------------------------------------ #
# verify_email()
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_verify_email_success():
    """Valid verification token marks email as verified."""
    user = _make_user(is_verified=False)
    uow = _make_uow(user=user)
    svc = _make_service(uow, user=user)

    result = await svc.verify_email("valid_email_token")

    user.verify_email.assert_called_once()
    uow.users.update.assert_awaited_once()


# ------------------------------------------------------------------ #
# get_current_user()
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_get_current_user_not_found_raises():
    """Missing user ID raises NotFoundException."""
    uow = _make_uow(user=None)
    svc = _make_service(uow)

    with pytest.raises(NotFoundException):
        await svc.get_current_user(uuid4())
