"""
UserModel — ORM mapping for the ``users`` table.

Maps to domain entity: app.domain.entities.user.User

Table design notes:
- email is unique, case-normalized at the application layer (lowercased).
- password_hash stores Argon2id hash produced by passlib; never plaintext.
- role uses a PostgreSQL ENUM type for DB-level constraint.
- is_active / is_verified drive access control logic in the auth layer.
- avatar_url is nullable; populated when user uploads a profile photo.
- Soft delete inherited from AuditableModel (is_deleted / deleted_at).
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String, Text
from sqlalchemy.dialects.postgresql import ENUM as PGENUM
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import AuditableModel

if TYPE_CHECKING:
    from app.infrastructure.database.models.resume import ResumeModel
    from app.infrastructure.database.models.interview_session import InterviewSessionModel
    from app.infrastructure.database.models.report import ReportModel

# PostgreSQL ENUM type — creates a reusable type object in the DB
user_role_enum = PGENUM(
    "user", "premium", "admin",
    name="user_role",
    create_type=True,
)


class UserModel(AuditableModel):
    """
    Persisted representation of a platform user.

    Relationships (lazy by default — use selectinload / joinedload explicitly):
        resumes          → list[ResumeModel]
        sessions         → list[InterviewSessionModel]
        reports          → list[ReportModel]
    """

    __tablename__ = "users"

    # ── Identity ────────────────────────────────────────────────────────────
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
        comment="Lowercase email address — unique per user.",
    )
    full_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Display name shown in the UI.",
    )

    # ── Authentication ───────────────────────────────────────────────────────
    # Nullable because future OAuth users may not have a local password.
    password_hash: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Argon2id hash of the user's password. NULL for OAuth-only accounts.",
    )

    # ── Status flags ────────────────────────────────────────────────────────
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
        comment="False when the account is suspended or banned.",
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
        comment="True after the user has verified their email address.",
    )

    # ── Role ────────────────────────────────────────────────────────────────
    role: Mapped[str] = mapped_column(
        user_role_enum,
        nullable=False,
        default="user",
        server_default="user",
        index=True,
        comment="RBAC role: user | premium | admin.",
    )

    # ── Profile ─────────────────────────────────────────────────────────────
    avatar_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="URL to the user's profile photo (S3 or CDN URL).",
    )

    # ── Relationships (declared here; loaded by caller) ──────────────────────
    resumes: Mapped[list["ResumeModel"]] = relationship(
        "ResumeModel",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="noload",
    )
    sessions: Mapped[list["InterviewSessionModel"]] = relationship(
        "InterviewSessionModel",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="noload",
    )
    reports: Mapped[list["ReportModel"]] = relationship(
        "ReportModel",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="noload",
    )

    # ── Table-level constraints / indexes ────────────────────────────────────
    __table_args__ = (
        # Partial index: fast lookup for active non-deleted users by email
        # (Alembic renders this via __table_args__)
        # Index("ix_users_email_active", "email", postgresql_where="is_deleted = false"),
        {"comment": "Platform user accounts and authentication credentials."},
    )
