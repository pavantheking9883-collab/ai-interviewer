"""
User Profile Service Implementation
"""

from uuid import UUID

from app.application.common.event_dispatcher import IEventDispatcher
from app.application.common.exceptions import (
    ConflictException,
    InvalidStateException,
    NotFoundException,
    ValidationException,
    map_domain_exception,
)
from app.application.common.unit_of_work import IUnitOfWork
from app.application.dtos.common import PaginationRequest
from app.application.dtos.user_dtos import (
    UpdateProfileRequest,
    UserListResponse,
    UserProfileResponse,
)
from app.application.services.interfaces.user_service import IUserService
from app.domain.entities.user import User
from app.domain.value_objects.email import Email


class UserService(IUserService):
    """
    User profile service implementation.

    Handles all user profile management: read, update, activate/deactivate,
    soft-delete, and admin listing.
    """

    def __init__(self, uow: IUnitOfWork, event_dispatcher: IEventDispatcher):
        self._uow = uow
        self._events = event_dispatcher

    # ------------------------------------------------------------------ #
    # Profile read
    # ------------------------------------------------------------------ #

    async def get_profile(self, user_id: UUID) -> UserProfileResponse:
        """Get user profile by ID."""
        try:
            async with self._uow:
                user = await self._uow.users.get(user_id)
                if user is None:
                    raise NotFoundException("User", user_id)
            return self._to_response(user)

        except NotFoundException:
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def get_user_by_email(self, email: str) -> UserProfileResponse:
        """Get user by email address."""
        try:
            async with self._uow:
                user = await self._uow.users.find_by_email(email.lower())
                if user is None:
                    raise NotFoundException("User", email)
            return self._to_response(user)

        except NotFoundException:
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Profile update
    # ------------------------------------------------------------------ #

    async def update_profile(
        self, user_id: UUID, request: UpdateProfileRequest
    ) -> UserProfileResponse:
        """Update user profile fields."""
        try:
            async with self._uow:
                user = await self._uow.users.get(user_id)
                if user is None:
                    raise NotFoundException("User", user_id)

                # Email change — check uniqueness first
                if request.email and request.email.lower() != user.email.value:
                    new_email_vo = Email(value=request.email)
                    conflict = await self._uow.users.find_by_email(new_email_vo.value)
                    if conflict is not None:
                        raise ConflictException(
                            f"Email '{request.email}' is already in use"
                        )
                    user.update_email(new_email_vo)

                if request.full_name:
                    user.update_full_name(request.full_name)

                await self._uow.users.update(user)
                events = user.collect_events()

            await self._events.dispatch_many(events)
            return self._to_response(user)

        except (NotFoundException, ConflictException, ValidationException):
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Account activation / deactivation
    # ------------------------------------------------------------------ #

    async def activate_account(self, user_id: UUID) -> UserProfileResponse:
        """Activate a deactivated user account."""
        try:
            async with self._uow:
                user = await self._uow.users.get(user_id)
                if user is None:
                    raise NotFoundException("User", user_id)

                user.activate()
                await self._uow.users.update(user)
                events = user.collect_events()

            await self._events.dispatch_many(events)
            return self._to_response(user)

        except NotFoundException:
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    async def deactivate_account(
        self, user_id: UUID, reason: str | None = None
    ) -> None:
        """Deactivate user account."""
        try:
            async with self._uow:
                user = await self._uow.users.get(user_id)
                if user is None:
                    raise NotFoundException("User", user_id)

                # Guard: block if user has an in-progress interview
                active_sessions = await self._uow.interview_sessions.find_active_by_user(
                    user_id
                )
                if active_sessions:
                    raise InvalidStateException(
                        "Cannot deactivate account while an interview is in progress. "
                        "Please complete or cancel the interview first.",
                        current_state="has_active_interview",
                    )

                user.deactivate(reason=reason)
                await self._uow.users.update(user)
                events = user.collect_events()

            await self._events.dispatch_many(events)

        except (NotFoundException, InvalidStateException, Exception):
            raise

    # ------------------------------------------------------------------ #
    # Soft delete
    # ------------------------------------------------------------------ #

    async def delete_account(self, user_id: UUID) -> None:
        """Soft-delete user account."""
        try:
            async with self._uow:
                user = await self._uow.users.get(user_id)
                if user is None:
                    raise NotFoundException("User", user_id)

                active_sessions = await self._uow.interview_sessions.find_active_by_user(
                    user_id
                )
                if active_sessions:
                    raise InvalidStateException(
                        "Cannot delete account while an interview is in progress.",
                        current_state="has_active_interview",
                    )

                await self._uow.users.delete(user_id)

        except NotFoundException:
            raise
        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Admin listing
    # ------------------------------------------------------------------ #

    async def list_users(
        self,
        pagination: PaginationRequest,
        role_filter: str | None = None,
    ) -> UserListResponse:
        """List all users (admin only)."""
        try:
            async with self._uow:
                users = await self._uow.users.list(
                    skip=pagination.skip,
                    limit=pagination.limit,
                    role=role_filter,
                )
                total = await self._uow.users.count(role=role_filter)

            return UserListResponse(
                users=[self._to_response(u) for u in users],
                total=total,
            )

        except Exception as exc:
            raise map_domain_exception(exc)

    # ------------------------------------------------------------------ #
    # Private helpers
    # ------------------------------------------------------------------ #

    @staticmethod
    def _to_response(user: User) -> UserProfileResponse:
        return UserProfileResponse(
            id=user.id,
            email=user.email.value,
            full_name=user.full_name,
            role=user.role.value,
            is_active=user.is_active,
            is_verified=user.is_verified,
            created_at=user.created_at,
            updated_at=user.updated_at,
            last_login_at=user.last_login_at,
        )
