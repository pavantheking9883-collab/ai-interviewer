"""EmotionSnapshot domain entity (Emotion Engine — v1.1)."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domain.value_objects.emotion_signal import EmotionSignal


def _utcnow() -> datetime:
    return datetime.now(tz=timezone.utc)


@dataclass
class EmotionSnapshot:
    """
    Behavioral signals captured for one interview turn.
    Produced by the EmotionEngine asynchronously after each answer.
    All probability scores are 0.0–1.0.
    """

    id: uuid.UUID
    session_id: uuid.UUID
    turn_no: int
    confidence: float           # 0.0–1.0
    nervousness: float
    excitement: float
    confusion: float
    frustration: float
    speaking_pace_wpm: float    # words per minute
    hesitation_rate: float      # hesitation events per minute
    energy_level: float         # normalized RMS amplitude 0–1
    dominant_signal: EmotionSignal = EmotionSignal.NEUTRAL
    answer_id: uuid.UUID | None = None
    captured_at: datetime = field(default_factory=_utcnow)

    @classmethod
    def create(
        cls,
        session_id: uuid.UUID,
        turn_no: int,
        scores: dict[str, float],
        speaking_pace_wpm: float = 0.0,
        hesitation_rate: float = 0.0,
        energy_level: float = 0.5,
        answer_id: uuid.UUID | None = None,
    ) -> "EmotionSnapshot":
        dominant = max(
            (k for k in scores if k in EmotionSignal._value2member_map_),
            key=lambda k: scores.get(k, 0.0),
            default=EmotionSignal.NEUTRAL,
        )
        return cls(
            id=uuid.uuid4(),
            session_id=session_id,
            turn_no=turn_no,
            confidence=round(scores.get("CONFIDENT", 0.0), 3),
            nervousness=round(scores.get("NERVOUS", 0.0), 3),
            excitement=round(scores.get("EXCITED", 0.0), 3),
            confusion=round(scores.get("CONFUSED", 0.0), 3),
            frustration=round(scores.get("FRUSTRATED", 0.0), 3),
            speaking_pace_wpm=round(speaking_pace_wpm, 1),
            hesitation_rate=round(hesitation_rate, 2),
            energy_level=round(energy_level, 3),
            dominant_signal=EmotionSignal(dominant) if dominant != EmotionSignal.NEUTRAL else EmotionSignal.NEUTRAL,
            answer_id=answer_id,
        )
