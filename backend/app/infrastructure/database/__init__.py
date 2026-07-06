"""
Database infrastructure package.

Exports the public API for all database concerns:
  - engine / session factory
  - base ORM model
  - init / dispose helpers used by the app lifespan
"""
from app.infrastructure.database.engine import (
    build_engine,
    dispose_engine,
    get_engine,
)
from app.infrastructure.database.session import (
    AsyncSessionFactory,
    get_async_session,
    get_db,
)
from app.infrastructure.database.base import Base, mapper_registry

__all__ = [
    "Base",
    "mapper_registry",
    "build_engine",
    "dispose_engine",
    "get_engine",
    "AsyncSessionFactory",
    "get_async_session",
    "get_db",
]
