"""FeedbackItem domain entity."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field


@dataclass
class FeedbackItem:
    """A single dimension's feedback within an interview report."""

    id: uuid.UUID
    report_id: uuid.UUID
    dimension: str          # "Technical Knowledge", "Communication", etc.
    score: float
    feedback_text: str
    examples: list[str] = field(default_factory=list)
    priority: str = "MEDIUM"   # "HIGH" | "MEDIUM" | "LOW"

    @staticmethod
    def create(
        report_id: uuid.UUID,
        dimension: str,
        score: float,
        feedback_text: str,
        examples: list[str] | None = None,
        priority: str = "MEDIUM",
    ) -> "FeedbackItem":
        return FeedbackItem(
            id=uuid.uuid4(),
            report_id=report_id,
            dimension=dimension,
            score=round(score, 2),
            feedback_text=feedback_text,
            examples=examples or [],
            priority=priority,
        )
