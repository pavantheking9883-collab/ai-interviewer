"""
SQLAlchemy ORM Base Classes
=============================
Defines the declarative base and reusable mixin classes that every ORM model
inherits from.

Class hierarchy:
  Base                     — declarative base (registry + metadata)
  ├── UUIDPrimaryKeyMixin  — id: UUID (server default gen_random_uuid())
  ├── TimestampMixin       — created_at / updated_at (auto-managed)
  ├── SoftDeleteMixin      — deleted_at / is_deleted; filter helper
  ├── VersionMixin         — version integer for optimistic locking
  └── AuditMixin           — created_by_id / updated_by_id (nullable UUIDs)

Concrete ORM models combine these via multiple inheritance:

    class UserModel(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
        __tablename__ = "users"
        ...

Design notes:
- ``__abstract__ = True`` on all mixins prevents SQLAlchemy from treating
  them as standalone mapped classes.
- ``server_default`` on created_at uses ``func.now()`` so the DB fills the
  value even for rows inserted outside the ORM (migrations, seeds).
- ``onupdate=func.now()`` on updated_at ensures it is refreshed on every
  UPDATE without the application having to remember to set it.
- The ``version`` column uses ``__mapper_args__`` to configure SQLAlchemy's
  built-in optimistic locking (version_id_col).
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, MappedColumn, mapped_column, registry

# ── Declarative base ───────────────────────────────────────────────────────

mapper_registry = registry()


class Base(DeclarativeBase):
    """
    Declarative base for all ORM models.

    Inheriting from DeclarativeBase gives us:
    - A shared MetaData object (used by Alembic for autogenerate).
    - Type-annotated column mapping via Mapped[].
    - The registry that tracks all mapped classes.
    """

    registry = mapper_registry
    metadata = mapper_registry.metadata

    # Allow subclasses to define __repr__ with all mapped column names/values
    def __repr__(self) -> str:
        cols = {
            c.key: getattr(self, c.key)
            for c in self.__table__.columns  # type: ignore[attr-defined]
        }
        attrs = ", ".join(f"{k}={v!r}" for k, v in cols.items())
        return f"<{type(self).__name__}({attrs})>"

    def to_dict(self) -> dict[str, Any]:
        """Return a plain dict of all column values (useful for debugging/logging)."""
        return {
            c.key: getattr(self, c.key)
            for c in self.__table__.columns  # type: ignore[attr-defined]
        }


# ── Mixins ─────────────────────────────────────────────────────────────────

class UUIDPrimaryKeyMixin:
    """
    Adds ``id`` as a UUID primary key.

    Uses PostgreSQL's ``gen_random_uuid()`` as the server-side default so
    rows inserted by migrations or raw SQL also get a valid UUID.
    The Python side uses ``uuid.uuid4()`` as a default_factory so the value
    is available immediately after instantiation (before flush).
    """

    __abstract__ = True

    id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid(),
        comment="Primary key — universally unique identifier.",
    )


class TimestampMixin:
    """
    Adds ``created_at`` and ``updated_at`` columns managed by the database.

    - ``created_at``  — set once on INSERT; never modified.
    - ``updated_at``  — set on INSERT, updated on every UPDATE.

    Both store timezone-aware UTC timestamps.
    """

    __abstract__ = True

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="UTC timestamp when this row was first created.",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="UTC timestamp when this row was last updated.",
    )


class SoftDeleteMixin:
    """
    Adds soft-delete support.

    Instead of physical DELETE, set ``deleted_at`` to the current timestamp.
    ``is_deleted`` is a convenience boolean derived from ``deleted_at IS NOT NULL``.

    Usage:
        # Mark as deleted
        model.deleted_at = datetime.now(timezone.utc)
        model.is_deleted = True
        await session.flush()

        # Query only active rows (repositories apply this automatically)
        select(Model).where(Model.is_deleted.is_(False))
    """

    __abstract__ = True

    is_deleted: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
        index=True,
        comment="True when this row has been soft-deleted.",
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        comment="UTC timestamp when this row was soft-deleted. NULL = active.",
    )

    def soft_delete(self) -> None:
        """Mark this record as deleted without removing it from the database."""
        from datetime import timezone
        self.is_deleted = True
        self.deleted_at = datetime.now(tz=timezone.utc)

    def restore(self) -> None:
        """Restore a soft-deleted record."""
        self.is_deleted = False
        self.deleted_at = None


class VersionMixin:
    """
    Adds optimistic locking via a ``version`` integer column.

    SQLAlchemy will automatically:
    1. Include ``WHERE version = :version`` in every UPDATE statement.
    2. Increment ``version`` on successful update.
    3. Raise ``StaleDataError`` if the WHERE clause matches 0 rows
       (meaning another writer modified the row first).

    This prevents lost-update anomalies without taking row-level locks.
    """

    __abstract__ = True

    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
        comment="Optimistic locking counter — incremented on each UPDATE.",
    )

    __mapper_args__: dict[str, Any] = {"version_id_col": version}


class AuditMixin:
    """
    Adds ``created_by_id`` and ``updated_by_id`` for human-readable audit trails.

    These are nullable UUIDs referencing the user who created / last updated
    the record. They are NOT foreign keys at the DB level to avoid circular
    references and to allow system-generated rows (no user context).
    """

    __abstract__ = True

    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=True,
        default=None,
        comment="User ID who created this record. NULL for system-generated rows.",
    )
    updated_by_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=True,
        default=None,
        comment="User ID who last updated this record.",
    )


# ── Convenience composite base ─────────────────────────────────────────────

class AuditableModel(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, VersionMixin):
    """
    Full-featured base for important business entities.

    Provides: UUID PK, timestamps, soft-delete, optimistic locking.

    Usage:
        class UserModel(AuditableModel):
            __tablename__ = "users"
            email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
            ...
    """

    __abstract__ = True
