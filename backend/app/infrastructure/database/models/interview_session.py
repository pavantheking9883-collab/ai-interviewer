"""
InterviewSessionModel — ORM mapping for the ``interview_sessions`` table.

Maps to domain entity: app.domain.entities.interview_session.InterviewSession

Table design notes:
- interview_type / difficulty / status use PostgreSQL ENUMs matching domain value objects.
- config / session_metadata are JSONB for flexible per-session settings without schema changes.
- resume_id / jd_id are nullable — sessions may be created without either.
- duration_secs is derived from (ended_at - started_at) but stored for fast querying.
- persona_id is a string key pointing to the persona configuration (Phase 11+).
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import ENUM as PGENUM, JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import AuditableModel

if TYPE_CHECKING:
    from app.infrastructure.database.models.user import UserModel
    from app.infrastructure.database.models.resume import ResumeModel
    from app.infrastructure.database.models.job_description import JobDescriptionModel
    from app.infrastructure.database.models.question import QuestionModel
    from app.infrastructure.database.models.report import ReportModel

# ── PostgreSQL ENUMs (match domain value objects exactly) ──────────────────

session_status_enum = PGENUM(
    "PENDING", "ACTIVE", "PAUSED", "COMPLETING", "COMPLETED", "FAILED", "ABANDONED",
    name="session_status",
    create_type=True,
)

interview_type_enum = PGENUM(
    "HR", "TECHNICAL", "BEHAVIORAL", "MIXED",
    name="interview_type",
    create_type=True,
)

difficulty_level_enum = PGENUM(
    "EASY", "MEDIUM", "HARD", "ADAPTIVE",
    name="difficulty_level",
    create_type=True,
)


class InterviewSessionModel(AuditableModel):
    """
    Persisted interview session.

    Relationships:
        user          → UserModel (many-to-one)
        resume        → ResumeModel | None (many-to-one)
        job_description → JobDescriptionModel | None (many-to-one)
        questions     → list[QuestionModel]
        report        → ReportModel | None (one-to-one)
    """

    __tablename__ = "interview_sessions"

    # ── Foreign Keys ────────────────────────────────────────────────────────
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="User who owns this session.",
    )
    resume_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("resumes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Optional resume used for this session.",
    )
    jd_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("job_descriptions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Optional job description used for this session.",
    )

    # ── Configuration ────────────────────────────────────────────────────────
    interview_type: Mapped[str] = mapped_column(
        interview_type_enum,
        nullable=False,
        index=True,
        comment="Category of interview: HR | TECHNICAL | BEHAVIORAL | MIXED.",
    )
    difficulty: Mapped[str] = mapped_column(
        difficulty_level_enum,
        nullable=False,
        comment="Initial difficulty: EASY | MEDIUM | HARD | ADAPTIVE.",
    )
    persona_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="default",
        server_default="default",
        comment="Interviewer persona key (Phase 11+).",
    )
    language: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="en",
        server_default="en",
        comment="BCP-47 language code for the session.",
    )
    config: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
        comment="Per-session configuration overrides (max_questions, topics, etc.).",
    )

    # ── Lifecycle ────────────────────────────────────────────────────────────
    status: Mapped[str] = mapped_column(
        session_status_enum,
        nullable=False,
        default="PENDING",
        server_default="PENDING",
        index=True,
        comment="Current lifecycle state of the session.",
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="UTC timestamp when the session transitioned to ACTIVE.",
    )
    ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="UTC timestamp when the session reached a terminal state.",
    )
    duration_secs: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Total session duration in seconds (ended_at - started_at).",
    )

    # ── Aggregate metrics ────────────────────────────────────────────────────
    total_questions: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
        comment="Running count of questions asked in this session.",
    )
    overall_score: Mapped[float | None] = mapped_column(
        nullable=True,
        comment="Final aggregate score (0–10) computed by the ScoringEngine.",
    )

    # ── Flexible metadata ────────────────────────────────────────────────────
    session_metadata: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
        comment="Arbitrary runtime metadata (emotion snapshots, fast-path flags, etc.).",
    )

    # ── Relationships ────────────────────────────────────────────────────────
    user: Mapped["UserModel"] = relationship(
        "UserModel",
        back_populates="sessions",
        lazy="noload",
    )
    resume: Mapped["ResumeModel | None"] = relationship(
        "ResumeModel",
        back_populates="sessions",
        lazy="noload",
    )
    job_description: Mapped["JobDescriptionModel | None"] = relationship(
        "JobDescriptionModel",
        back_populates="sessions",
        lazy="noload",
    )
    questions: Mapped[list["QuestionModel"]] = relationship(
        "QuestionModel",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="QuestionModel.sequence_no",
        lazy="noload",
    )
    report: Mapped["ReportModel | None"] = relationship(
        "ReportModel",
        back_populates="session",
        cascade="all, delete-orphan",
        uselist=False,
        lazy="noload",
    )

    __table_args__ = (
        {"comment": "Interview session lifecycle records."},
    )
