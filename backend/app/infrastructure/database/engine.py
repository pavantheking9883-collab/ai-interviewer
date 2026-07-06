"""
SQLAlchemy Async Engine Factory
================================
Provides a single, process-wide async engine built from Settings.

Design decisions:
- One engine per process (pool is shared across all coroutines).
- asyncpg driver is required — postgresql+asyncpg:// scheme.
- pool_pre_ping=True validates connections before handing them out;
  eliminates "server closed the connection unexpectedly" in long-running apps.
- NullPool used for tests so every test gets a fresh connection and there
  is no cross-test state leakage through idle pooled connections.
- connect_args are asyncpg-specific for SSL and timeout tuning.

Usage:
    from app.infrastructure.database.engine import build_engine, get_engine, dispose_engine

    # In app lifespan startup:
    build_engine(settings)

    # In tests — override with NullPool:
    build_engine(settings, use_null_pool=True)

    # In app lifespan shutdown:
    await dispose_engine()
"""
from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool

logger = logging.getLogger(__name__)

# Module-level singleton — set by build_engine(), consumed by get_engine()
_engine: AsyncEngine | None = None


def build_engine(
    database_url: str,
    pool_size: int = 25,
    max_overflow: int = 10,
    pool_timeout: int = 30,
    echo: bool = False,
    use_null_pool: bool = False,
) -> AsyncEngine:
    """
    Create (or re-create) the process-wide async engine.

    Args:
        database_url:   asyncpg-compatible URL, e.g.
                        ``postgresql+asyncpg://user:pass@host:5432/dbname``
        pool_size:      Number of persistent connections in the pool.
        max_overflow:   Extra connections allowed above pool_size.
        pool_timeout:   Seconds to wait for a connection from the pool.
        echo:           Log all SQL statements (never True in production).
        use_null_pool:  Use NullPool (recommended for test suites).
    Returns:
        The configured AsyncEngine.
    """
    global _engine

    kwargs: dict[str, Any] = {
        "echo": echo,
        "future": True,  # SQLAlchemy 2.x style
        "connect_args": {
            # asyncpg-specific: terminate idle connections after 60 s
            "command_timeout": 60,
            # asyncpg sends a connection-level timeout for every statement
            "timeout": pool_timeout,
        },
    }

    if use_null_pool:
        # NullPool: each checkout opens a fresh TCP connection.
        # Ideal for test suites where we rollback at transaction level.
        kwargs["poolclass"] = NullPool
        logger.debug("engine: using NullPool (test mode)")
    else:
        kwargs.update(
            {
                "pool_size": pool_size,
                "max_overflow": max_overflow,
                "pool_timeout": pool_timeout,
                "pool_pre_ping": True,   # validate connections on checkout
                "pool_recycle": 1800,    # recycle connections after 30 min
            }
        )
        logger.debug(
            "engine: pool_size=%d max_overflow=%d pool_timeout=%d",
            pool_size,
            max_overflow,
            pool_timeout,
        )

    _engine = create_async_engine(database_url, **kwargs)
    logger.info("engine: async engine created for %s", _redact_url(database_url))
    return _engine


def get_engine() -> AsyncEngine:
    """
    Return the process-wide engine.

    Raises:
        RuntimeError: if ``build_engine()`` has not been called yet.
    """
    if _engine is None:
        raise RuntimeError(
            "Database engine has not been initialised. "
            "Call build_engine() during application startup."
        )
    return _engine


async def dispose_engine() -> None:
    """
    Gracefully dispose all pooled connections.

    Must be called during application shutdown to avoid 'connection pool
    was disposed before all connections were returned' warnings.
    """
    global _engine
    if _engine is not None:
        await _engine.dispose()
        _engine = None
        logger.info("engine: disposed — all connections closed")


def _redact_url(url: str) -> str:
    """Return the host/db portion of the URL without credentials."""
    try:
        # postgresql+asyncpg://user:pass@host:port/db  →  host:port/db
        return url.split("@", 1)[1]
    except IndexError:
        return url
