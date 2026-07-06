"""Score domain entity (4-dimension legacy scorer)."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone


def _utcnow() -> datetime:
    return datetime.now(tz=timezone.utc)


@dataclass
class Score:
    """
    Per-answer score produced by the legacy ScoringEngine.
    4 dimensions: relevance, depth, clarity, confidence_tone.
    """

    id: uuid.UUID
    answer_id: uuid.UUID
    session_id: uuid.UUID
    relevance: float        # 0.0–10.0
    depth: float            # 0.0–10.0
    clarity: float          # 0.0–10.0
    confidence_tone: float  # 0.0–10.0
    overall: float          # weighted aggregate
    reasoning: str | None = None
    scored_at: datetime = field(default_factory=_utcnow)

    @staticmethod
    def compute_overall(
        relevance: float,
        depth: float,
        clarity: float,
        confidence_tone: float,
    ) -> float:
        """Compute the weighted overall score."""
        return round(
            relevance * 0.25
            + depth * 0.30
            + clarity * 0.25
            + confidence_tone * 0.20,
            2,
        )
