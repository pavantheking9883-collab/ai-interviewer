"""EvaluationRecord domain entity (8-dimension Evaluation Engine — v1.1)."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone


def _utcnow() -> datetime:
    return datetime.now(tz=timezone.utc)


# Weights for the 8 evaluation dimensions (must sum to 1.0)
EVALUATION_WEIGHTS: dict[str, float] = {
    "technical_accuracy": 0.20,
    "communication":      0.15,
    "confidence_score":   0.15,
    "grammar":            0.05,
    "vocabulary":         0.05,
    "reasoning":          0.20,
    "completeness":       0.10,
    "relevance":          0.10,
}


@dataclass
class EvaluationRecord:
    """
    Multi-dimensional answer evaluation produced by the EvaluationEngine.
    All scores are 0.0–10.0.
    """

    id: uuid.UUID
    answer_id: uuid.UUID
    session_id: uuid.UUID
    technical_accuracy: float   # 0.0–10.0
    communication: float
    confidence_score: float
    grammar: float
    vocabulary: float
    reasoning: float
    completeness: float
    relevance: float
    overall: float              # weighted aggregate
    reasoning_text: str | None = None
    evaluated_at: datetime = field(default_factory=_utcnow)

    @staticmethod
    def compute_overall(scores: dict[str, float]) -> float:
        """Compute weighted overall from dimension scores dict."""
        total = sum(
            scores.get(dim, 0.0) * weight
            for dim, weight in EVALUATION_WEIGHTS.items()
        )
        return round(min(max(total, 0.0), 10.0), 2)

    @classmethod
    def create(
        cls,
        answer_id: uuid.UUID,
        session_id: uuid.UUID,
        scores: dict[str, float],
        reasoning_text: str | None = None,
    ) -> "EvaluationRecord":
        overall = cls.compute_overall(scores)
        return cls(
            id=uuid.uuid4(),
            answer_id=answer_id,
            session_id=session_id,
            technical_accuracy=round(scores.get("technical_accuracy", 0.0), 2),
            communication=round(scores.get("communication", 0.0), 2),
            confidence_score=round(scores.get("confidence_score", 0.0), 2),
            grammar=round(scores.get("grammar", 0.0), 2),
            vocabulary=round(scores.get("vocabulary", 0.0), 2),
            reasoning=round(scores.get("reasoning", 0.0), 2),
            completeness=round(scores.get("completeness", 0.0), 2),
            relevance=round(scores.get("relevance", 0.0), 2),
            overall=overall,
            reasoning_text=reasoning_text,
        )
