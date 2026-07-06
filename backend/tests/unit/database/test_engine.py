"""
Unit tests for the database engine factory.

No real database connection required — tests verify:
  - build_engine() creates an engine correctly
  - get_engine() raises if not initialised
  - _redact_url() strips credentials correctly
  - NullPool flag is honoured

Markers: unit
"""
from __future__ import annotations

import pytest
from sqlalchemy.pool import NullPool

import app.infrastructure.database.engine as engine_module
from app.infrastructure.database.engine import (
    _redact_url,
    build_engine,
    dispose_engine,
    get_engine,
)


@pytest.fixture(autouse=True)
async def reset_engine():
    """Reset module-level engine singleton before and after each test."""
    engine_module._engine = None
    yield
    if engine_module._engine is not None:
        await dispose_engine()
    engine_module._engine = None


class TestBuildEngine:

    def test_returns_async_engine(self):
        from sqlalchemy.ext.asyncio import AsyncEngine
        engine = build_engine(
            "postgresql+asyncpg://postgres:postgres@localhost:5432/test_db",
            use_null_pool=True,
        )
        assert isinstance(engine, AsyncEngine)

    def test_null_pool_used_when_flag_set(self):
        engine = build_engine(
            "postgresql+asyncpg://postgres:postgres@localhost:5432/test_db",
            use_null_pool=True,
        )
        assert engine.pool.__class__ is NullPool

    def test_stores_singleton(self):
        engine = build_engine(
            "postgresql+asyncpg://postgres:postgres@localhost:5432/test_db",
            use_null_pool=True,
        )
        assert engine_module._engine is engine

    def test_second_call_replaces_engine(self):
        e1 = build_engine(
            "postgresql+asyncpg://postgres:postgres@localhost:5432/test_db",
            use_null_pool=True,
        )
        e2 = build_engine(
            "postgresql+asyncpg://postgres:postgres@localhost:5432/test_db2",
            use_null_pool=True,
        )
        assert engine_module._engine is e2
        assert e1 is not e2


class TestGetEngine:

    def test_raises_if_not_initialised(self):
        assert engine_module._engine is None
        with pytest.raises(RuntimeError, match="Database engine has not been initialised"):
            get_engine()

    def test_returns_built_engine(self):
        engine = build_engine(
            "postgresql+asyncpg://postgres:postgres@localhost:5432/test_db",
            use_null_pool=True,
        )
        assert get_engine() is engine


class TestRedactUrl:

    def test_strips_credentials(self):
        url = "postgresql+asyncpg://user:secretpass@db.host:5432/mydb"
        redacted = _redact_url(url)
        assert "secretpass" not in redacted
        assert "db.host:5432/mydb" in redacted

    def test_handles_url_without_credentials(self):
        url = "postgresql+asyncpg://localhost/mydb"
        # No @ separator — fallback returns full url
        result = _redact_url(url)
        assert result  # non-empty

    def test_handles_empty_string(self):
        result = _redact_url("")
        assert result == ""
