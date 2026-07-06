"""
Root conftest for all tests.

Provides:
- async test fixtures
- database test fixtures
- test database lifecycle
- transaction rollback per test
"""
import asyncio
import os
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings, get_settings
from app.infrastructure.database.base import Base


# ============================================================================
# EVENT LOOP & ASYNC FIXTURES
# ============================================================================

@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create event loop for the entire test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ============================================================================
# TEST SETTINGS
# ============================================================================

@pytest.fixture(scope="session")
def test_settings() -> Settings:
    """Override settings for tests."""
    # Force test environment
    os.environ["ENVIRONMENT"] = "test"
    os.environ["DATABASE_URL"] = "postgresql+asyncpg://postgres:postgres@localhost:5432/ai_interview_test"
    os.environ["SECRET_KEY"] = "test-secret-key-min-32-chars-long!!"
    os.environ["JWT_ALGORITHM"] = "HS256"
    os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "30"
    
    settings = get_settings()
    # Clear the cache to get fresh settings with test env vars
    get_settings.cache_clear()
    return get_settings()


# ============================================================================
# DATABASE ENGINE & SESSION FIXTURES
# ============================================================================

@pytest_asyncio.fixture(scope="session")
async def test_engine(test_settings: Settings) -> AsyncGenerator[AsyncEngine, None]:
    """
    Create test database engine.
    
    Uses NullPool for tests to avoid connection pool issues.
    Creates all tables at session start, drops at session end.
    """
    engine = create_async_engine(
        test_settings.database_url,
        echo=test_settings.debug,
        poolclass=None,  # NullPool
        connect_args={"server_settings": {"jit": "off"}},
    )
    
    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    # Drop all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def db_session(test_engine: AsyncEngine) -> AsyncGenerator[AsyncSession, None]:
    """
    Create a new database session for each test.
    
    Uses nested transactions with SAVEPOINT for rollback after each test.
    This ensures test isolation without recreating tables.
    """
    # Start a connection
    async with test_engine.connect() as connection:
        # Begin a transaction
        async with connection.begin() as transaction:
            # Create session bound to this connection
            async_session_maker = async_sessionmaker(
                bind=connection,
                class_=AsyncSession,
                expire_on_commit=False,
                autoflush=False,
                autocommit=False,
            )
            
            session = async_session_maker()
            
            # Begin a nested transaction (SAVEPOINT)
            await connection.begin_nested()
            
            # Setup listener to recreate SAVEPOINT after each commit
            @event.listens_for(session.sync_session, "after_transaction_end")
            def restart_savepoint(session, transaction):
                if transaction.nested and not transaction._parent.nested:
                    # Re-establish SAVEPOINT
                    session.begin_nested()
            
            yield session
            
            await session.close()
            # Rollback the transaction (discards all changes)
            await transaction.rollback()


# ============================================================================
# DATABASE HEALTH CHECK
# ============================================================================

@pytest_asyncio.fixture(scope="session", autouse=True)
async def verify_test_database(test_engine: AsyncEngine) -> None:
    """
    Verify test database is accessible before running tests.
    """
    async with test_engine.connect() as conn:
        result = await conn.execute(text("SELECT 1"))
        assert result.scalar() == 1, "Test database health check failed"
