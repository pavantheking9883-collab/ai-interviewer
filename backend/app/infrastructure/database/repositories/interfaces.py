"""
Repository Port Interfaces (Abstract Base Classes).

These ABCs define the contract that every feature-specific repository must
satisfy.  They live in the infrastructure layer (not domain) because they
reference SQLAlchemy's AsyncSession — an infrastructure concern.

Domain services receive these ABCs via constructor injection, ensuring they
never depend on a concrete ORM implementation.

Each interface is thin — it inherits the full CRUD surface from BaseRepository
and adds domain-specific query methods relevant to that entity.

Phase 2:  Interfaces defined here (no implementations yet).
Phase 3+: Concrete implementations added in feature-specific files.
"""
from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.repositories.base import BaseRepository


# ── User Repository Interface ──────────────────────────────────────────────

class IUserRepository(ABC):
    """Contract for user persistence operations."""

    @abstractmethod
    async def get_by_email(
        self,
        email: str,
        session: AsyncSession,
        *,
        include_deleted: bool = False,
    ) -> Any | None:
        """Return a UserModel by email (case-insensitive)."""
        ...

    @abstractmethod
    async def email_exists(self, email: str, session: AsyncSession) -> bool:
        """Return True if an active user with this email already exists."""
        ...

    @abstractmethod
    async def get_by_id(
        self,
        entity_id: uuid.UUID,
        session: AsyncSession,
        *,
        include_deleted: bool = False,
    ) -> Any | None:
        """Return a UserModel by PK."""
        ...


# ── Resume Repository Interface ────────────────────────────────────────────

class IResumeRepository(ABC):
    """Contract for resume persistence operations."""

    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: uuid.UUID,
        session: AsyncSession,
        *,
        active_only: bool = True,
    ) -> list[Any]:
        """Return all resumes belonging to a user."""
        ...

    @abstractmethod
    async def get_active_resume(
        self,
        user_id: uuid.UUID,
        session: AsyncSession,
    ) -> Any | None:
        """Return the single active resume for a user."""
        ...


# ── Interview Session Repository Interface ─────────────────────────────────

class IInterviewSessionRepository(ABC):
    """Contract for interview session persistence operations."""

    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: uuid.UUID,
        session: AsyncSession,
        *,
        status: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> list[Any]:
        """Return sessions for a user, optionally filtered by status."""
        ...

    @abstractmethod
    async def get_active_session(
        self,
        user_id: uuid.UUID,
        session: AsyncSession,
    ) -> Any | None:
        """Return the single ACTIVE session for a user (if any)."""
        ...

    @abstractmethod
    async def count_by_user_id(
        self,
        user_id: uuid.UUID,
        session: AsyncSession,
    ) -> int:
        """Count all sessions owned by a user."""
        ...


# ── Question Repository Interface ──────────────────────────────────────────

class IQuestionRepository(ABC):
    """Contract for question persistence operations."""

    @abstractmethod
    async def get_by_session_id(
        self,
        session_id: uuid.UUID,
        session: AsyncSession,
    ) -> list[Any]:
        """Return all questions for a session, ordered by sequence_no."""
        ...

    @abstractmethod
    async def get_latest(
        self,
        session_id: uuid.UUID,
        db_session: AsyncSession,
    ) -> Any | None:
        """Return the last question asked in a session."""
        ...


# ── Answer Repository Interface ────────────────────────────────────────────

class IAnswerRepository(ABC):
    """Contract for answer persistence operations."""

    @abstractmethod
    async def get_by_session_id(
        self,
        session_id: uuid.UUID,
        session: AsyncSession,
    ) -> list[Any]:
        """Return all answers for a session."""
        ...

    @abstractmethod
    async def get_by_question_id(
        self,
        question_id: uuid.UUID,
        session: AsyncSession,
    ) -> Any | None:
        """Return the answer for a specific question."""
        ...


# ── Score Repository Interface ─────────────────────────────────────────────

class IScoreRepository(ABC):
    """Contract for score persistence operations."""

    @abstractmethod
    async def get_by_session_id(
        self,
        session_id: uuid.UUID,
        session: AsyncSession,
    ) -> list[Any]:
        """Return all scores for a session."""
        ...

    @abstractmethod
    async def get_session_average(
        self,
        session_id: uuid.UUID,
        db_session: AsyncSession,
    ) -> float | None:
        """Return the average overall score for a session."""
        ...


# ── Report Repository Interface ────────────────────────────────────────────

class IReportRepository(ABC):
    """Contract for report persistence operations."""

    @abstractmethod
    async def get_by_session_id(
        self,
        session_id: uuid.UUID,
        session: AsyncSession,
    ) -> Any | None:
        """Return the report for a completed session."""
        ...

    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: uuid.UUID,
        session: AsyncSession,
        *,
        offset: int = 0,
        limit: int = 20,
    ) -> list[Any]:
        """Return reports for a user, newest first."""
        ...
