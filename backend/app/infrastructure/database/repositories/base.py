"""
BaseRepository — generic async repository for SQLAlchemy 2 ORM models.

Design:
  - Generic over ModelT (ORM model) and IdT (PK type, default UUID).
  - All methods accept an AsyncSession injected by the caller
    (Unit of Work pattern — the session/transaction lives outside the repo).
  - Zero business logic — pure persistence mechanics only.
  - Soft-delete aware: get / list / count filter out deleted rows by default.
  - Optimistic locking via the version column is handled transparently by
    SQLAlchemy's built-in version_id_col mechanism.

Usage:
    class UserRepository(BaseRepository[UserModel, UUID]):
        MODEL = UserModel

    async with get_async_session() as session:
        repo = UserRepository()
        user = await repo.get_by_id(uuid_val, session)
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Generic, Sequence, TypeVar

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.base import Base, SoftDeleteMixin
from app.shared.exceptions import DatabaseException

logger = logging.getLogger(__name__)

ModelT = TypeVar("ModelT", bound=Base)
IdT = TypeVar("IdT", bound=Any)


class BaseRepository(Generic[ModelT, IdT]):
    """
    Generic async repository providing standard CRUD operations.

    Subclasses MUST set the ``MODEL`` class attribute:

        class UserRepository(BaseRepository[UserModel, UUID]):
            MODEL = UserModel
    """

    MODEL: type[ModelT]

    # ── helpers ────────────────────────────────────────────────────────────

    def _supports_soft_delete(self) -> bool:
        return issubclass(self.MODEL, SoftDeleteMixin)  # type: ignore[arg-type]

    def _active_filter(self) -> Any:
        """Return the ``is_deleted = false`` clause when model supports it."""
        if self._supports_soft_delete():
            return self.MODEL.is_deleted.is_(False)  # type: ignore[attr-defined]
        return None

    def _apply_active_filter(self, stmt: Any, include_deleted: bool = False) -> Any:
        if not include_deleted:
            flt = self._active_filter()
            if flt is not None:
                return stmt.where(flt)
        return stmt

    # ── CREATE ─────────────────────────────────────────────────────────────

    async def add(self, model: ModelT, session: AsyncSession) -> ModelT:
        """
        Persist a new model instance.

        The session is flushed (not committed) so the PK is available after
        this call, but the transaction is not yet committed.
        """
        try:
            session.add(model)
            await session.flush()
            await session.refresh(model)
            logger.debug(
                "repo.add: %s id=%s",
                type(model).__name__,
                getattr(model, "id", "?"),
            )
            return model
        except Exception as exc:
            logger.error("repo.add failed: %s — %s", type(model).__name__, exc)
            raise DatabaseException(str(exc)) from exc

    async def add_many(
        self, models: list[ModelT], session: AsyncSession
    ) -> list[ModelT]:
        """Bulk-add a list of models in a single flush."""
        try:
            session.add_all(models)
            await session.flush()
            for m in models:
                await session.refresh(m)
            logger.debug("repo.add_many: %d × %s", len(models), self.MODEL.__name__)
            return models
        except Exception as exc:
            logger.error("repo.add_many failed: %s — %s", self.MODEL.__name__, exc)
            raise DatabaseException(str(exc)) from exc

    # ── READ ───────────────────────────────────────────────────────────────

    async def get_by_id(
        self,
        entity_id: IdT,
        session: AsyncSession,
        *,
        include_deleted: bool = False,
    ) -> ModelT | None:
        """
        Return a single model by primary key, or ``None`` if not found.

        Args:
            entity_id:       PK value (UUID).
            session:         Active async session.
            include_deleted: When True, soft-deleted rows are also returned.
        """
        try:
            stmt = select(self.MODEL).where(self.MODEL.id == entity_id)  # type: ignore[attr-defined]
            stmt = self._apply_active_filter(stmt, include_deleted)
            result = await session.execute(stmt)
            return result.scalar_one_or_none()
        except Exception as exc:
            logger.error("repo.get_by_id failed: %s — %s", self.MODEL.__name__, exc)
            raise DatabaseException(str(exc)) from exc

    async def get_many_by_ids(
        self,
        entity_ids: list[IdT],
        session: AsyncSession,
        *,
        include_deleted: bool = False,
    ) -> list[ModelT]:
        """Return all models whose id is in ``entity_ids``."""
        if not entity_ids:
            return []
        try:
            stmt = select(self.MODEL).where(
                self.MODEL.id.in_(entity_ids)  # type: ignore[attr-defined]
            )
            stmt = self._apply_active_filter(stmt, include_deleted)
            result = await session.execute(stmt)
            return list(result.scalars().all())
        except Exception as exc:
            raise DatabaseException(str(exc)) from exc

    async def list(
        self,
        session: AsyncSession,
        *,
        offset: int = 0,
        limit: int = 20,
        order_by: Any | None = None,
        include_deleted: bool = False,
        filters: list[Any] | None = None,
    ) -> list[ModelT]:
        """
        Return a paginated list of models.

        Args:
            session:         Active async session.
            offset:          Number of rows to skip (pagination).
            limit:           Maximum rows to return (max 500 enforced internally).
            order_by:        SQLAlchemy column expression, e.g. ``UserModel.created_at.desc()``.
            include_deleted: Include soft-deleted rows.
            filters:         Additional WHERE clauses as a list of column expressions.
        """
        limit = min(limit, 500)  # hard cap
        try:
            stmt = select(self.MODEL)
            stmt = self._apply_active_filter(stmt, include_deleted)
            if filters:
                for flt in filters:
                    stmt = stmt.where(flt)
            if order_by is not None:
                stmt = stmt.order_by(order_by)
            else:
                # Default: most recently created first
                if hasattr(self.MODEL, "created_at"):
                    stmt = stmt.order_by(
                        self.MODEL.created_at.desc()  # type: ignore[attr-defined]
                    )
            stmt = stmt.offset(offset).limit(limit)
            result = await session.execute(stmt)
            return list(result.scalars().all())
        except Exception as exc:
            raise DatabaseException(str(exc)) from exc

    async def count(
        self,
        session: AsyncSession,
        *,
        include_deleted: bool = False,
        filters: list[Any] | None = None,
    ) -> int:
        """Return the total number of rows matching the optional filters."""
        try:
            stmt = select(func.count()).select_from(self.MODEL)
            stmt = self._apply_active_filter(stmt, include_deleted)
            if filters:
                for flt in filters:
                    stmt = stmt.where(flt)
            result = await session.execute(stmt)
            return result.scalar_one()
        except Exception as exc:
            raise DatabaseException(str(exc)) from exc

    async def exists(
        self,
        entity_id: IdT,
        session: AsyncSession,
        *,
        include_deleted: bool = False,
    ) -> bool:
        """Return True if a row with the given PK exists."""
        model = await self.get_by_id(entity_id, session, include_deleted=include_deleted)
        return model is not None

    # ── UPDATE ─────────────────────────────────────────────────────────────

    async def update(self, model: ModelT, session: AsyncSession) -> ModelT:
        """
        Persist changes to an already-tracked model instance.

        The model must have been loaded in the current session.
        SQLAlchemy's optimistic lock (version column) will raise
        ``StaleDataError`` if another writer modified the row concurrently.
        """
        try:
            # Mark as dirty so SQLAlchemy will flush the UPDATE
            session.add(model)
            await session.flush()
            await session.refresh(model)
            logger.debug(
                "repo.update: %s id=%s",
                type(model).__name__,
                getattr(model, "id", "?"),
            )
            return model
        except Exception as exc:
            logger.error("repo.update failed: %s — %s", type(model).__name__, exc)
            raise DatabaseException(str(exc)) from exc

    async def update_fields(
        self,
        entity_id: IdT,
        session: AsyncSession,
        **kwargs: Any,
    ) -> int:
        """
        Bulk UPDATE specific fields without loading the model into memory.

        Returns the number of affected rows (0 if not found).

        Usage:
            updated = await repo.update_fields(
                user_id, session, is_active=False
            )
        """
        try:
            stmt = (
                update(self.MODEL)  # type: ignore[arg-type]
                .where(self.MODEL.id == entity_id)  # type: ignore[attr-defined]
                .values(**kwargs)
                .execution_options(synchronize_session="fetch")
            )
            result = await session.execute(stmt)
            await session.flush()
            return result.rowcount  # type: ignore[return-value]
        except Exception as exc:
            raise DatabaseException(str(exc)) from exc

    # ── DELETE ─────────────────────────────────────────────────────────────

    async def soft_delete(
        self,
        entity_id: IdT,
        session: AsyncSession,
    ) -> bool:
        """
        Soft-delete a model by setting ``is_deleted=True`` and ``deleted_at=now()``.

        Returns True if the row was found and marked; False if not found.
        Raises ``TypeError`` if the model does not support soft-delete.
        """
        if not self._supports_soft_delete():
            raise TypeError(
                f"{self.MODEL.__name__} does not support soft delete. "
                "Use hard_delete() instead."
            )
        model = await self.get_by_id(entity_id, session)
        if model is None:
            return False
        model.soft_delete()  # type: ignore[attr-defined]
        await session.flush()
        logger.debug(
            "repo.soft_delete: %s id=%s",
            self.MODEL.__name__,
            entity_id,
        )
        return True

    async def hard_delete(
        self,
        entity_id: IdT,
        session: AsyncSession,
    ) -> bool:
        """
        Physically DELETE the row from the database.

        Prefer ``soft_delete()`` for entities that need audit trails.
        Returns True if the row was found and deleted.
        """
        model = await self.get_by_id(entity_id, session, include_deleted=True)
        if model is None:
            return False
        await session.delete(model)
        await session.flush()
        logger.debug(
            "repo.hard_delete: %s id=%s",
            self.MODEL.__name__,
            entity_id,
        )
        return True

    async def restore(
        self,
        entity_id: IdT,
        session: AsyncSession,
    ) -> bool:
        """
        Restore a soft-deleted row.

        Returns True if found and restored; False if not found.
        """
        if not self._supports_soft_delete():
            raise TypeError(f"{self.MODEL.__name__} does not support restore.")
        model = await self.get_by_id(entity_id, session, include_deleted=True)
        if model is None or not model.is_deleted:  # type: ignore[attr-defined]
            return False
        model.restore()  # type: ignore[attr-defined]
        await session.flush()
        return True

    # ── Pagination helper ──────────────────────────────────────────────────

    async def paginate(
        self,
        session: AsyncSession,
        *,
        page: int = 1,
        page_size: int = 20,
        order_by: Any | None = None,
        include_deleted: bool = False,
        filters: list[Any] | None = None,
    ) -> dict[str, Any]:
        """
        Return a paginated response dict compatible with the API pagination schema.

        Returns:
            {
                "items":       list[ModelT],
                "total":       int,
                "page":        int,
                "page_size":   int,
                "total_pages": int,
                "has_next":    bool,
                "has_prev":    bool,
            }
        """
        page = max(page, 1)
        page_size = min(max(page_size, 1), 500)
        offset = (page - 1) * page_size

        total = await self.count(
            session,
            include_deleted=include_deleted,
            filters=filters,
        )
        items = await self.list(
            session,
            offset=offset,
            limit=page_size,
            order_by=order_by,
            include_deleted=include_deleted,
            filters=filters,
        )

        total_pages = max(1, (total + page_size - 1) // page_size)
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1,
        }
