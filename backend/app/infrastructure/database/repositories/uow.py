"""
Unit of Work — transaction scope manager.

The Unit of Work (UoW) ensures that all operations within a single business
transaction either all succeed (commit) or all fail (rollback) atomically.

Design:
  - UnitOfWork is an async context manager.
  - It opens ONE session and ONE transaction for its entire lifespan.
  - Repositories are instantiated inside the UoW and share the same session.
  - The caller decides whether to commit or let the context manager roll back.
  - Nested UoW is NOT supported — use savepoints if needed (Phase 4+).

Usage (in a use-case/service):

    async with UnitOfWork() as uow:
        user = UserModel(email="alice@example.com", full_name="Alice")
        await uow.users.add(user, uow.session)
        await uow.commit()           # ← explicit commit

    # On exception inside the `async with` block, rollback is automatic.

FastAPI dependency pattern:

    async def create_user(
        body: UserCreateRequest,
        uow: UnitOfWork = Depends(get_unit_of_work),
    ) -> UserResponse:
        async with uow:
            ...
            await uow.commit()
"""
from __future__ import annotations

import logging
from types import TracebackType
from typing import TYPE_CHECKING, AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.session import _get_factory

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class UnitOfWork:
    """
    Async Unit of Work that wraps a single SQLAlchemy ``AsyncSession``.

    Lazily initialises feature-specific repositories as attributes so callers
    can do ``uow.users``, ``uow.sessions``, etc. without manually constructing
    repository instances.

    Repository attributes are added in Phase 2–4 as each feature is built.
    They are all listed here (commented) so future engineers know where to add
    them — DO NOT add business logic here.
    """

    def __init__(self) -> None:
        self._session: AsyncSession | None = None

    # ── Async context manager ──────────────────────────────────────────────

    async def __aenter__(self) -> "UnitOfWork":
        factory = _get_factory()
        self._session = factory()
        await self._session.__aenter__()
        logger.debug("uow: transaction opened")
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if exc_type is not None:
            await self.rollback()
            logger.debug("uow: transaction rolled back (exception: %s)", exc_type.__name__)
        await self._session.__aexit__(exc_type, exc_val, exc_tb)  # type: ignore[union-attr]
        self._session = None

    # ── Session access ─────────────────────────────────────────────────────

    @property
    def session(self) -> AsyncSession:
        """Return the active session. Raises if UoW has not been entered."""
        if self._session is None:
            raise RuntimeError(
                "UnitOfWork has not been entered. "
                "Use `async with UnitOfWork() as uow:`."
            )
        return self._session

    # ── Transaction control ────────────────────────────────────────────────

    async def commit(self) -> None:
        """
        Commit the current transaction.

        Should be called once at the end of a successful use-case execution.
        """
        await self.session.commit()
        logger.debug("uow: transaction committed")

    async def rollback(self) -> None:
        """Roll back the current transaction."""
        await self.session.rollback()
        logger.debug("uow: transaction rolled back")

    async def flush(self) -> None:
        """
        Flush pending changes to the DB without committing.

        Useful when you need generated PK values before committing.
        """
        await self.session.flush()
        logger.debug("uow: session flushed")

    # ── Repository accessors (populated as features are implemented) ────────
    #
    # Pattern:
    #   @cached_property
    #   def users(self) -> UserRepository:
    #       from app.infrastructure.database.repositories.user_repository import UserRepository
    #       return UserRepository()
    #
    # Using @cached_property ensures one instance per UoW lifecycle.
    # All repos share self.session, so they operate in the same transaction.
    #
    # Phase 3+ will add:
    #   users, sessions, resumes, questions, answers, scores,
    #   evaluation_records, reports, job_descriptions


# ── FastAPI dependency ─────────────────────────────────────────────────────

async def get_unit_of_work() -> AsyncGenerator["UnitOfWork", None]:
    """
    FastAPI dependency that yields a UnitOfWork per request.

    Usage in route:
        @router.post("/users")
        async def create_user(uow: UnitOfWork = Depends(get_unit_of_work)):
            async with uow:
                ...
                await uow.commit()
    """
    uow = UnitOfWork()
    try:
        yield uow
    finally:
        # Ensure the session is closed even if the route handler raises
        if uow._session is not None:
            await uow._session.close()
