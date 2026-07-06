"""
AnswerModel — ORM mapping for the ``answers`` table.

Maps to domain entity: app.domain.entities.answer.Answer

Each row is a candidate's spoken (transcribed) response to a single question.
One question → at most one answer (one-to-one).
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
    from app.infrastructure.database.models.question import QuestionModel
    from app.infrastructure.database.models.score import ScoreModel
    from app.infrastructure.database.models.evaluation_record import EvaluationRecordModel


class AnswerModel(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Candidate's spoken answer to one interview question.

    Relationships:
        question          → QuestionModel (one-to-one, mandatory)
        score             → ScoreModel | None
        evaluation_record → EvaluationRecordModel | None
    """

    __tablename__ = "answers"

    # ── Foreign Keys ────────────────────────────────────────────────────────
    question_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("questions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,   # enforces one-to-one with question
        index=True,
        comment="The question this answer responds to.",
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Denormalised session FK for efficient session-level queries.",
    )

    # ── Transcript ───────────────────────────────────────────────────────────
    transcript_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Full STT transcription of the candidate's spoken answer.",
    )
    answered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        comment="UTC timestamp when the answer transcription was completed.",
    )

    # ── Audio metadata ───────────────────────────────────────────────────────
    audio_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="S3 URL of the raw audio recording (stored only if consent given).",
    )
    duration_secs: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        comment="Length of the spoken answer in seconds.",
    )
    stt_confidence: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        comment="STT confidence score 0.0–1.0 returned by Faster-Whisper.",
    )

    # ── Relationships ────────────────────────────────────────────────────────
    question: Mapped["QuestionModel"] = relationship(
        "QuestionModel",
        back_populates="answer",
        lazy="noload",
    )
    score: Mapped["ScoreModel | None"] = relationship(
        "ScoreModel",
        back_populates="answer",
        cascade="all, delete-orphan",
        uselist=False,
        lazy="noload",
    )
    evaluation_record: Mapped["EvaluationRecordModel | None"] = relationship(
        "EvaluationRecordModel",
        back_populates="answer",
        cascade="all, delete-orphan",
        uselist=False,
        lazy="noload",
    )

    __table_args__ = (
        {"comment": "Candidate spoken answers (STT transcriptions) for interview questions."},
    )
