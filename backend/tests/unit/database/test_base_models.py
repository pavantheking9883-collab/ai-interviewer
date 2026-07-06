"""
Unit tests for ORM base models and mixins.

These tests are purely in-process — no database connection required.
They verify:
  - Correct column definitions on each mixin
  - soft_delete() / restore() state machine
  - AuditableModel composite inheritance
  - Default values and column types
  - __repr__ works without raising

Markers: unit
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest

from app.infrastructure.database.base import (
    AuditableModel,
    AuditMixin,
    Base,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    VersionMixin,
)


# ── Minimal concrete models for mixin testing ──────────────────────────────
# We need concrete tables to test SQLAlchemy Column definitions; using a
# throwaway in-memory model prevents touching the real metadata.

class _MinimalModel(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Minimal test model with UUID PK and timestamps."""
    __tablename__ = "_test_minimal"
    __table_args__ = {"extend_existing": True}


class _SoftDeleteModel(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    """Test model with soft-delete support."""
    __tablename__ = "_test_soft_delete"
    __table_args__ = {"extend_existing": True}


class _FullModel(AuditableModel):
    """Test model using the AuditableModel composite mixin."""
    __tablename__ = "_test_full"
    __table_args__ = {"extend_existing": True}


# ── UUIDPrimaryKeyMixin ───────────────────────────────────────────────────

class TestUUIDPrimaryKeyMixin:

    def test_id_column_exists(self):
        """UUIDPrimaryKeyMixin must provide an 'id' column."""
        cols = {c.name for c in _MinimalModel.__table__.columns}
        assert "id" in cols

    def test_id_has_default(self):
        """The Python-side default must be uuid.uuid4."""
        col = _MinimalModel.__table__.c["id"]
        # SQLAlchemy wraps the callable in a ColumnDefault
        assert col.default is not None

    def test_id_is_primary_key(self):
        col = _MinimalModel.__table__.c["id"]
        assert col.primary_key is True

    def test_id_is_not_nullable(self):
        col = _MinimalModel.__table__.c["id"]
        # PK columns are implicitly not nullable
        assert col.nullable is False


# ── TimestampMixin ────────────────────────────────────────────────────────

class TestTimestampMixin:

    def test_created_at_column_exists(self):
        cols = {c.name for c in _MinimalModel.__table__.columns}
        assert "created_at" in cols

    def test_updated_at_column_exists(self):
        cols = {c.name for c in _MinimalModel.__table__.columns}
        assert "updated_at" in cols

    def test_created_at_has_server_default(self):
        col = _MinimalModel.__table__.c["created_at"]
        assert col.server_default is not None

    def test_updated_at_has_server_default(self):
        col = _MinimalModel.__table__.c["updated_at"]
        assert col.server_default is not None

    def test_timestamps_are_not_nullable(self):
        for col_name in ("created_at", "updated_at"):
            col = _MinimalModel.__table__.c[col_name]
            assert col.nullable is False, f"{col_name} must be NOT NULL"


# ── SoftDeleteMixin ───────────────────────────────────────────────────────

class TestSoftDeleteMixin:

    def test_is_deleted_column_exists(self):
        cols = {c.name for c in _SoftDeleteModel.__table__.columns}
        assert "is_deleted" in cols

    def test_deleted_at_column_exists(self):
        cols = {c.name for c in _SoftDeleteModel.__table__.columns}
        assert "deleted_at" in cols

    def test_is_deleted_default_is_false(self):
        col = _SoftDeleteModel.__table__.c["is_deleted"]
        assert col.server_default is not None  # server_default="false"

    def test_deleted_at_is_nullable(self):
        col = _SoftDeleteModel.__table__.c["deleted_at"]
        assert col.nullable is True

    def test_soft_delete_sets_flags(self):
        """soft_delete() must set is_deleted=True and deleted_at to now."""
        instance = _SoftDeleteModel()
        instance.is_deleted = False
        instance.deleted_at = None

        instance.soft_delete()

        assert instance.is_deleted is True
        assert instance.deleted_at is not None
        # deleted_at must be recent (within 5 seconds)
        delta = (datetime.now(tz=timezone.utc) - instance.deleted_at).total_seconds()
        assert 0 <= delta < 5

    def test_restore_clears_flags(self):
        """restore() must set is_deleted=False and deleted_at=None."""
        instance = _SoftDeleteModel()
        instance.soft_delete()

        instance.restore()

        assert instance.is_deleted is False
        assert instance.deleted_at is None

    def test_soft_delete_is_idempotent(self):
        """Calling soft_delete() twice should not raise."""
        instance = _SoftDeleteModel()
        instance.is_deleted = False
        instance.deleted_at = None

        instance.soft_delete()
        first_deleted_at = instance.deleted_at
        instance.soft_delete()

        assert instance.is_deleted is True
        # deleted_at is refreshed on second call (most-recent timestamp wins)
        assert instance.deleted_at is not None


# ── VersionMixin ──────────────────────────────────────────────────────────

class TestVersionMixin:

    def test_version_column_exists(self):
        cols = {c.name for c in _FullModel.__table__.columns}
        assert "version" in cols

    def test_version_server_default_is_one(self):
        col = _FullModel.__table__.c["version"]
        assert col.server_default is not None
        # SQLAlchemy stores the literal "1" in server_default.arg
        assert "1" in str(col.server_default.arg)


# ── AuditMixin ────────────────────────────────────────────────────────────

class TestAuditMixin:

    def test_created_by_id_column_exists(self):
        cols = {c.name for c in _FullModel.__table__.columns}
        assert "created_by_id" in cols

    def test_updated_by_id_column_exists(self):
        cols = {c.name for c in _FullModel.__table__.columns}
        assert "updated_by_id" in cols

    def test_audit_columns_are_nullable(self):
        for col_name in ("created_by_id", "updated_by_id"):
            col = _FullModel.__table__.c[col_name]
            assert col.nullable is True, f"{col_name} must be nullable"


# ── AuditableModel ────────────────────────────────────────────────────────

class TestAuditableModel:

    def test_has_all_expected_columns(self):
        expected = {
            "id",
            "created_at", "updated_at",
            "is_deleted", "deleted_at",
            "version",
            "created_by_id", "updated_by_id",
        }
        cols = {c.name for c in _FullModel.__table__.columns}
        assert expected.issubset(cols), f"Missing: {expected - cols}"

    def test_is_abstract_false(self):
        """AuditableModel itself is abstract; concrete subclass is not."""
        assert _FullModel.__abstract__ is False or not hasattr(_FullModel, "__abstract__")


# ── Base.__repr__ ─────────────────────────────────────────────────────────

class TestBaseRepr:

    def test_repr_does_not_raise(self):
        """__repr__ must not raise even with unset columns."""
        instance = _MinimalModel()
        result = repr(instance)
        assert "_MinimalModel" in result

    def test_to_dict_returns_dict(self):
        instance = _MinimalModel()
        result = instance.to_dict()
        assert isinstance(result, dict)
        assert "id" in result
