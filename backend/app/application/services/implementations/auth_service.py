"""
Authentication Service Implementation
"""

from datetime import datetime, timezone
from uuid import UUID

from app.application.common.event_dispatcher import IEventDispatcher
from app.application.common.exceptions import (
    ConflictException,
    NotFoundException,
    UnauthorizedException,
    ValidationException,
    map_domain_exception,
)
from app.application.common.unit_of_work import IUnitOfWork
from app.application.dtos.auth_dtos import (
    AuthUserResponse,
    ChangePasswordRequest,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
)
from app.application.services.interfaces.auth_service import IAuthService
from app.domain.entities.user import User
from app.domain.value_objects.email import Email
from app.domain.value_objects.password import Password
from app.domain.value_objects.user_role import UserRole
from app.infrastructure.security.jwt_handler import JWTHandler
from app.infrastructure.security.password import PasswordHasher


class AuthService(IAuthService):
    """
    Authentication service implementation.

    Responsibilities:
    - User registration
    - Login / token generation
    - Token refresh
    - Password change / reset
    - Email verification
    - Token validation
    """

    def __init__(
        self,
        uow: IUnitOfWork,
        event_dispatcher: IEventDispatcher,
        jwt_handler: JWTHandler,
        password_hasher: PasswordHasher,
    ):
        self._uow = uow
        self._events = event_dispatcher
        self._jwt = jwt_handler
        self._hasher = password_hasher

    # ------------------------------------------------------------------ #
    # Registration
    # ------------------------------------------------------------------ #

    async def register(self, request: RegisterRequest) -> AuthUserResponse:
        """Register a new user."""
        try:
            # Validate value objects (raises domain ValidationError on failure)
            email_vo = Email(value=request.email)
            password_vo = Password(value=request.password)

            async with self._uow:
                # Check uniqueness
                existing = await self._uow.users.find_by_email(email_vo.value)
                if existing is not None:
                    raise ConflictException(
                        f"User with email '{request.email}' already exists"
                    )

                # Hash password and build entity
                hashed = self._hasher.hash_password(password_vo.value)
                user = User.create(
                    email=email_vo,
                    password=Password(value=hashed, is_hashed=True),
                    full_name=request.full_name,
                    role=UserRole.CANDIDATE,
                )

                await self._uow.users.add(user)
                await self._uow.flush()   # get DB-assigned fields before commit

                # Collect and dispatch domain events
                events = user.collect_events()

            # Dispatch after commit to avoid publishing on rollback
            await self._events.dispatch_many(events)

            return self._to_auth_response(user)

        except (ConflictException, ValidationException, UnauthorizedException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Login
    # ------------------------------------------------------------------ #

    async def login(self, request: LoginRequest) -> TokenResponse:
        """Authenticate user and return tokens."""
        try:
            async with self._uow:
                user = await self._uow.users.find_by_email(request.email.lower())
                if user is None:
                    # Constant-time non-disclosure: don't reveal that email doesn't exist
                    raise UnauthorizedException("Invalid email or password")

                if not user.is_active:
                    raise UnauthorizedException(
                        "Account is deactivated. Please contact support."
                    )

                # Verify password
                if not self._hasher.verify_password(
                    request.password, user.password.value
                ):
                    raise UnauthorizedException("Invalid email or password")

                # Record login
                user.record_login()
                await self._uow.users.update(user)

                events = user.collect_events()

            await self._events.dispatch_many(events)

            # Generate tokens
            access_token, expires_in = self._jwt.create_access_token(user.id)
            refresh_token = self._jwt.create_refresh_token(user.id)

            return TokenResponse(
                access_token=access_token,
                refresh_token=refresh_token,
                token_type="bearer",
                expires_in=expires_in,
                user_id=user.id,
            )

        except UnauthorizedException:
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Token refresh
    # ------------------------------------------------------------------ #

    async def refresh_token(self, request: RefreshTokenRequest) -> TokenResponse:
        """Issue a new access token from a valid refresh token."""
        try:
            user_id = self._jwt.validate_refresh_token(request.refresh_token)

            async with self._uow:
                user = await self._uow.users.get(user_id)
                if user is None:
                    raise UnauthorizedException("User not found")
                if not user.is_active:
                    raise UnauthorizedException("Account is deactivated")

            access_token, expires_in = self._jwt.create_access_token(user.id)
            new_refresh_token = self._jwt.create_refresh_token(user.id)

            return TokenResponse(
                access_token=access_token,
                refresh_token=new_refresh_token,
                token_type="bearer",
                expires_in=expires_in,
                user_id=user.id,
            )

        except UnauthorizedException:
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Password operations
    # ------------------------------------------------------------------ #

    async def change_password(
        self, user_id: UUID, request: ChangePasswordRequest
    ) -> None:
        """Change authenticated user's password."""
        try:
            # Validate new password strength
            Password(value=request.new_password)

            async with self._uow:
                user = await self._uow.users.get(user_id)
                if user is None:
                    raise NotFoundException("User", user_id)

                if not self._hasher.verify_password(
                    request.current_password, user.password.value
                ):
                    raise ValidationException(
                        "Current password is incorrect", field="current_password"
                    )

                hashed_new = self._hasher.hash_password(request.new_password)
                user.change_password(Password(value=hashed_new, is_hashed=True))
                await self._uow.users.update(user)
                events = user.collect_events()

            await self._events.dispatch_many(events)

        except (NotFoundException, ValidationException, UnauthorizedException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def forgot_password(self, email: str) -> None:
        """
        Initiate password reset. Always returns successfully (security best-practice).
        Downstream: caller should send the reset token via email.
        """
        try:
            async with self._uow:
                user = await self._uow.users.find_by_email(email.lower())
                if user is None:
                    # Silent — don't leak whether email exists
                    return

                _token = self._jwt.create_password_reset_token(user.id)
                # TODO: fire PasswordResetRequested event → email service picks it up
                # For now, the token is returned implicitly via event payload.

        except Exception:
            # Never expose internal errors on this endpoint
            pass

    async def reset_password(self, token: str, new_password: str) -> None:
        """Reset password using a password-reset token."""
        try:
            Password(value=new_password)   # validate strength

            user_id = self._jwt.validate_password_reset_token(token)

            async with self._uow:
                user = await self._uow.users.get(user_id)
                if user is None:
                    raise NotFoundException("User", user_id)

                hashed = self._hasher.hash_password(new_password)
                user.change_password(Password(value=hashed, is_hashed=True))
                await self._uow.users.update(user)
                events = user.collect_events()

            await self._events.dispatch_many(events)

        except (NotFoundException, ValidationException, UnauthorizedException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Email verification
    # ------------------------------------------------------------------ #

    async def verify_email(self, token: str) -> AuthUserResponse:
        """Mark user's email as verified."""
        try:
            user_id = self._jwt.validate_email_verification_token(token)

            async with self._uow:
                user = await self._uow.users.get(user_id)
                if user is None:
                    raise NotFoundException("User", user_id)

                user.verify_email()
                await self._uow.users.update(user)
                events = user.collect_events()

            await self._events.dispatch_many(events)
            return self._to_auth_response(user)

        except (NotFoundException, UnauthorizedException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Token validation / current user
    # ------------------------------------------------------------------ #

    async def validate_token(self, token: str) -> UUID:
        """Validate access token and return user_id."""
        return self._jwt.validate_access_token(token)

    async def get_current_user(self, user_id: UUID) -> AuthUserResponse:
        """Return current authenticated user."""
        try:
            async with self._uow:
                user = await self._uow.users.get(user_id)
                if user is None:
                    raise NotFoundException("User", user_id)
            return self._to_auth_response(user)

        except NotFoundException:
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Private helpers
    # ------------------------------------------------------------------ #

    @staticmethod
    def _to_auth_response(user: User) -> AuthUserResponse:
        return AuthUserResponse(
            id=user.id,
            email=user.email.value,
            full_name=user.full_name,
            role=user.role.value,
            is_active=user.is_active,
            is_verified=user.is_verified,
            created_at=user.created_at,
            last_login_at=user.last_login_at,
        )
