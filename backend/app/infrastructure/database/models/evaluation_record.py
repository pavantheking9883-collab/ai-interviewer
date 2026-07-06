"""
EvaluationRecordModel — ORM mapping for the ``evaluation_records`` table.

Maps to domain entity: app.domain.entities.evaluation_record.EvaluationRecord

The EvaluationEngine (Phase 13+) produces a richer multi-dimensional evaluation
stored as a flexible JSONB document alongside typed scalar fields.

This is distinct from ScoreModel:
- ScoreModel:          4-dimension numeric score (legacy/fast path).
- EvaluationRecord:    Full LLM-generated evaluation with dimensions, feedback,
                       improvement suggestions, detected patterns.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base, UUIDPrimaryKeyMixin, TimestampMixin

if TYPE_CHECKING:
    from app.infrastructure.database.models.answer import AnswerModel


class EvaluationRecordModel(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Rich multi-dimensional evaluation for a single answer.

    Relationships:
        answer → AnswerModel (one-to-one, mandatory)
    """

    __tablename__ = "evaluation_records"

    # ── Foreign Keys ────────────────────────────────────────────────────────
    answer_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("answers.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
        comment="The answer that was evaluated.",
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Denormalised FK for session-level aggregate queries.",
    )

    # ── Aggregate score ──────────────────────────────────────────────────────
    overall_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="Aggregate evaluation score 0–10.",
    )

    # ── Dimensions (JSONB — flexible schema for future dimension additions) ──
    dimensions: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
        comment=(
            "Dimension scores keyed by dimension name. "
            "E.g. {technical_accuracy: 8.5, problem_solving: 7.0, ...}"
        ),
    )

    # ── Feedback ─────────────────────────────────────────────────────────────
    strengths: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default="[]",
        comment="List of identified strength points.",
    )
    weaknesses: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default="[]",
        comment="List of identified weakness points.",
    )
    improvement_suggestions: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default="[]",
        comment="Concrete improvement suggestions for the candidate.",
    )

    # ── Detected patterns ────────────────────────────────────────────────────
    detected_patterns: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default="[]",
        comment="Communication/content patterns detected across answers.",
    )

    # ── Model info ───────────────────────────────────────────────────────────
    evaluated_by: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="gemini",
        comment="LLM provider/model used for evaluation.",
    )
    raw_llm_response: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Raw LLM output before parsing (stored for debugging/audit).",
    )
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        comment="UTC timestamp when the evaluation was produced.",
    )

    # ── Relationships ────────────────────────────────────────────────────────
    answer: Mapped["AnswerModel"] = relationship(
        "AnswerModel",
        back_populates="evaluation_record",
        lazy="noload",
    )

    __table_args__ = (
        {"comment": "Rich multi-dimensional LLM evaluations for interview answers."},
    )
