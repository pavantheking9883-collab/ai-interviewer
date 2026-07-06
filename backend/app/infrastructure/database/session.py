"""
SQLAlchemy Async Session Factory
==================================
Provides:
  - ``AsyncSessionFactory`` — the session maker, bound to the engine.
  - ``get_async_session()`` — async context manager for manual usage.
  - ``get_db()``            — FastAPI Depends() generator for route handlers.

Design decisions:
  - expire_on_commit=False prevents lazy-load errors after commit in async code.
  - Sessions are NOT shared across requests; every request gets its own session.
  - The Unit of Work (uow.py) controls transaction boundaries; sessions should
    NOT be committed or rolled back directly in route handlers.

Usage (in FastAPI route):
    @router.get("/users/{user_id}")
    async def get_user(
        user_id: UUID,
        session: AsyncSession = Depends(get_db),
    ) -> UserResponse:
        user = await user_repo.get_by_id(user_id, session)
        ...

Usage (manual, e.g. background task):
    from app.infrastructure.database.session import get_async_session

    async with get_async_session() as session:
        result = await session.execute(select(UserModel))
"""
from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.infrastructure.database.engine import get_engine

# Module-level session factory — configured lazily on first use.
# build_session_factory() is called by init_db() which runs at app startup.
AsyncSessionFactory: async_sessionmaker[AsyncSession] | None = None


def build_session_factory() -> async_sessionmaker[AsyncSession]:
    """
    Create (or re-create) the session factory bound to the current engine.

    Must be called AFTER build_engine().
    Called automatically by init_db().
    """
    global AsyncSessionFactory

    engine = get_engine()
    AsyncSessionFactory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,  # Prevent DetachedInstanceError in async code
        autoflush=False,         # Manual flush gives finer control
        autocommit=False,        # Always explicit — managed by UoW
    )
    return AsyncSessionFactory


def _get_factory() -> async_sessionmaker[AsyncSession]:
    """Return the session factory, raising if not yet built."""
    if AsyncSessionFactory is None:
        raise RuntimeError(
            "Session factory not initialised. "
            "Ensure init_db() has been called during application startup."
        )
    return AsyncSessionFactory


@asynccontextmanager
async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Async context manager that yields a database session.

    Rolls back automatically on any exception.

    Usage:
        async with get_async_session() as session:
            result = await session.execute(select(UserModel))
    """
    factory = _get_factory()
    async with factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that yields a database session per request.

    Usage in route:
        async def my_route(db: AsyncSession = Depends(get_db)):
            ...
    """
    factory = _get_factory()
    async with factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
