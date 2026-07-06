"""
Integration test database fixtures.

Provides three fixture scopes for efficient test isolation:

┌────────────────────────────────────────────────────────────────────┐
│ Scope       │ Fixture            │ What it does                    │
├─────────────┼────────────────────┼─────────────────────────────────┤
│ session     │ db_engine          │ Single async engine (NullPool)  │
│ session     │ apply_migrations   │ alembic upgrade head once       │
│ function    │ db_session         │ Session wrapped in SAVEPOINT;   │
│             │                    │ rolled back after every test    │
│ function    │ uow                │ UnitOfWork using db_session     │
└────────────────────────────────────────────────────────────────────┘

Transaction-rollback strategy:
  1. ``apply_migrations`` creates all tables once per test session.
  2. Every test gets its own ``db_session`` which wraps the work in a
     nested transaction (SAVEPOINT).
  3. After the test function returns the session is rolled back to the
     SAVEPOINT — the outer transaction is never committed.
  4. This makes each test fully isolated without DROP/CREATE overhead.

Requirements:
  - PostgreSQL running and reachable at TEST_DATABASE_URL.
  - Run with: pytest tests/integration/ -m integration

Environment variables:
  TEST_DATABASE_URL  — defaults to postgresql+asyncpg://postgres:postgres@localhost:5432/ai_interview_test
"""
from __future__ import annotations

import os
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from app.infrastructure.database.base import Base
from app.infrastructure.database.engine import build_engine
from app.infrastructure.database.session import build_session_factory, _get_factory
from app.infrastructure.database.repositories.uow import UnitOfWork

# ── Test database URL ──────────────────────────────────────────────────────
# Use a dedicated test database so tests never touch dev/prod data.
TEST_DATABASE_URL: str = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/ai_interview_test",
)


# ── Session-scoped engine (created once per pytest session) ────────────────

@pytest_asyncio.fixture(scope="session")
async def db_engine():
    """
    Create a SQLAlchemy async engine for the test database.

    NullPool ensures no connection is reused between tests, preventing
    cross-test state through idle connections.
    """
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        future=True,
        poolclass=NullPool,
    )
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(scope="session")
async def apply_migrations(db_engine):
    """
    Run ``alembic upgrade head`` against the test database once per session.

    This creates all tables (users, resumes, interview_sessions, etc.).
    All test functions share these tables; isolation is via SAVEPOINT rollback.

    Also imports all models so SQLAlchemy's mapper is fully populated before
    any test runs — prevents 'mapper not configured' errors.
    """
    # Ensure all ORM models are imported so Base.metadata is fully populated
    import app.infrastructure.database.models  # noqa: F401 — side-effect import

    async with db_engine.begin() as conn:
        # Drop all tables first (clean slate for the test session)
        await conn.run_sync(Base.metadata.drop_all)
        # Create all tables from the current metadata
        await conn.run_sync(Base.metadata.create_all)

    yield

    # Teardown: drop tables after the entire test session completes
    async with db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


# ── Function-scoped session with SAVEPOINT rollback ────────────────────────

@pytest_asyncio.fixture
async def db_connection(db_engine, apply_migrations) -> AsyncGenerator[AsyncConnection, None]:
    """
    Yield a connection with an open transaction.

    The transaction is never committed — it is rolled back after the test.
    This is the outer transaction; db_session uses a nested SAVEPOINT inside it.
    """
    async with db_engine.connect() as conn:
        await conn.begin()
        yield conn
        await conn.rollback()


@pytest_asyncio.fixture
async def db_session(db_connection: AsyncConnection) -> AsyncGenerator[AsyncSession, None]:
    """
    Yield an AsyncSession bound to the test connection.

    Uses a nested transaction (SAVEPOINT) so that:
    - The test can call session.flush() / session.commit() (commits to savepoint).
    - After the test, we roll back to the outer transaction, undoing all changes.

    This gives tests a clean slate without DROP/CREATE table overhead.
    """
    # Create a session bound to the already-connected test connection
    session = AsyncSession(
        bind=db_connection,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
        join_transaction_mode="create_savepoint",
    )
    async with session:
        yield session
        await session.rollback()


# ── UnitOfWork fixture ─────────────────────────────────────────────────────

@pytest_asyncio.fixture
async def uow(db_session: AsyncSession) -> AsyncGenerator[UnitOfWork, None]:
    """
    Yield a UnitOfWork that uses the test session (transaction-isolated).

    Overrides the session factory so UoW uses the test's rollback-backed session
    instead of opening a real connection.
    """
    uow_instance = UnitOfWork()
    uow_instance._session = db_session  # inject test session directly
    yield uow_instance
    # No teardown needed — db_session fixture handles rollback


# ── Convenience data fixtures ──────────────────────────────────────────────

@pytest_asyncio.fixture
async def sample_user(db_session: AsyncSession):
    """
    Insert and return a UserModel for use in tests that need an existing user.

    Rolled back automatically after the test completes.
    """
    import uuid
    from app.infrastructure.database.models.user import UserModel

    user = UserModel(
        id=uuid.uuid4(),
        email="test.user@example.com",
        full_name="Test User",
        password_hash="$argon2id$...",  # fake hash — auth not tested here
        role="user",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def sample_admin(db_session: AsyncSession):
    """Insert and return an admin UserModel."""
    import uuid
    from app.infrastructure.database.models.user import UserModel

    admin = UserModel(
        id=uuid.uuid4(),
        email="admin@example.com",
        full_name="Platform Admin",
        password_hash="$argon2id$...",
        role="admin",
        is_active=True,
        is_verified=True,
    )
    db_session.add(admin)
    await db_session.flush()
    await db_session.refresh(admin)
    return admin
