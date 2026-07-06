"""
ScoreModel — ORM mapping for the ``scores`` table.

Maps to domain entity: app.domain.entities.score.Score

The ScoringEngine produces a 4-dimension score per answer:
  relevance, depth, clarity, confidence_tone → overall (weighted).

One answer → at most one score row (one-to-one).
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base, UUIDPrimaryKeyMixin, TimestampMixin

if TYPE_CHECKING:
    from app.infrastructure.database.models.answer import AnswerModel


class ScoreModel(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    4-dimension answer score from the ScoringEngine.

    Relationships:
        answer → AnswerModel (one-to-one, mandatory)
    """

    __tablename__ = "scores"

    # ── Foreign Keys ────────────────────────────────────────────────────────
    answer_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("answers.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
        comment="The answer that was scored.",
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Denormalised FK for session-level aggregate queries.",
    )

    # ── Score dimensions (0.0 – 10.0) ───────────────────────────────────────
    relevance: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="How relevant the answer is to the question asked. (0–10)",
    )
    depth: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="Depth and completeness of the answer. (0–10)",
    )
    clarity: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="Clarity and articulation of the answer. (0–10)",
    )
    confidence_tone: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="Vocal confidence and tone inferred from transcript. (0–10)",
    )
    overall: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="Weighted aggregate score. (0–10)",
    )

    # ── Reasoning ────────────────────────────────────────────────────────────
    reasoning: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="LLM-generated explanation of the score.",
    )
    scored_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        comment="UTC timestamp when the score was computed.",
    )

    # ── Relationships ────────────────────────────────────────────────────────
    answer: Mapped["AnswerModel"] = relationship(
        "AnswerModel",
        back_populates="score",
        lazy="noload",
    )

    __table_args__ = (
        {"comment": "Per-answer 4-dimension scores produced by the ScoringEngine."},
    )
