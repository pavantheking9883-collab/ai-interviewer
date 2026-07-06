"""SessionAnalytics domain entity (Analytics Engine — v1.1)."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def _utcnow() -> datetime:
    return datetime.now(tz=timezone.utc)


@dataclass
class SessionAnalytics:
    """Aggregate speech and coverage metrics for a completed interview session."""

    id: uuid.UUID
    session_id: uuid.UUID
    user_id: uuid.UUID
    avg_answer_length_words: int = 0
    total_user_speaking_secs: float = 0.0
    total_ai_speaking_secs: float = 0.0
    total_silence_secs: float = 0.0
    filler_word_count: int = 0
    filler_words_detected: dict[str, int] = field(default_factory=dict)
    vocabulary_richness: float = 0.0        # type-token ratio 0.0–1.0
    avg_speaking_speed_wpm: float = 0.0
    question_coverage_pct: float = 0.0
    topic_coverage: dict[str, Any] = field(default_factory=dict)
    difficulty_progression: list[dict[str, Any]] = field(default_factory=list)
    computed_at: datetime = field(default_factory=_utcnow)

    @staticmethod
    def create(session_id: uuid.UUID, user_id: uuid.UUID) -> "SessionAnalytics":
        return SessionAnalytics(id=uuid.uuid4(), session_id=session_id, user_id=user_id)
