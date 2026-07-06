"""
Database Initialisation and Teardown
======================================
Called by the FastAPI app lifespan (main.py).

init_db()   — builds engine, session factory; validates connectivity.
close_db()  — gracefully disposes all pooled connections.

These are the only two symbols main.py needs to import from this package.
"""
from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

from sqlalchemy import text

from app.infrastructure.database.engine import build_engine, dispose_engine
from app.infrastructure.database.session import build_session_factory, get_async_session

if TYPE_CHECKING:
    from app.config import Settings

logger = logging.getLogger(__name__)

# Retry settings for initial connectivity check
_CONNECT_RETRIES = 5
_CONNECT_RETRY_DELAY_S = 2.0


async def init_db(settings: "Settings") -> None:
    """
    Initialise the database layer during application startup.

    Steps:
    1. Build the async engine with pool configuration from Settings.
    2. Build the session factory.
    3. Verify connectivity with a ``SELECT 1`` (with retry).

    Raises:
        RuntimeError: if the database is unreachable after all retries.
    """
    logger.info("db: initialising database connection pool")

    build_engine(
        database_url=settings.DATABASE_URL,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_timeout=settings.DB_POOL_TIMEOUT,
        echo=settings.DB_ECHO,
        use_null_pool=False,
    )

    build_session_factory()

    # Verify the connection with retries (database may be slow to start in Docker)
    last_error: Exception | None = None
    for attempt in range(1, _CONNECT_RETRIES + 1):
        try:
            async with get_async_session() as session:
                await session.execute(text("SELECT 1"))
            logger.info("db: connection verified on attempt %d", attempt)
            return
        except Exception as exc:
            last_error = exc
            logger.warning(
                "db: connectivity check failed (attempt %d/%d): %s",
                attempt,
                _CONNECT_RETRIES,
                exc,
            )
            if attempt < _CONNECT_RETRIES:
                await asyncio.sleep(_CONNECT_RETRY_DELAY_S)

    raise RuntimeError(
        f"Database is unreachable after {_CONNECT_RETRIES} attempts. "
        f"Last error: {last_error}"
    )


async def close_db() -> None:
    """
    Gracefully dispose all pooled database connections.

    Called by the FastAPI app lifespan on shutdown.
    """
    logger.info("db: disposing connection pool")
    await dispose_engine()
    logger.info("db: all connections closed")


async def ping_db() -> bool:
    """
    Lightweight connectivity check used by the health endpoint.

    Returns:
        True  — database is reachable.
        False — database is unreachable (exception caught internally).
    """
    try:
        async with get_async_session() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception as exc:
        logger.error("db: ping failed: %s", exc)
        return False
