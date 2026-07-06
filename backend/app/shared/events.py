"""
Domain events.

Domain events are immutable records of things that happened within the domain.
They are published to the EventBus and consumed by subscribers.
All events are dataclasses with no behavior — pure data.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional


def _utcnow() -> datetime:
    """Return current UTC time."""
    return datetime.now(tz=timezone.utc)


def _new_event_id() -> uuid.UUID:
    """Generate a new UUID v4 event ID."""
    return uuid.uuid4()


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class DomainEvent:
    """
    Base class for all domain events.

    Attributes:
        event_id: Unique identifier for deduplication.
        session_id: The interview session this event belongs to.
        timestamp: UTC timestamp of when the event occurred.
        event_type: String identifier for routing and logging.
    """

    session_id: uuid.UUID
    event_type: str
    event_id: uuid.UUID = field(default_factory=_new_event_id)
    timestamp: datetime = field(default_factory=_utcnow)

    def to_dict(self) -> dict[str, Any]:
        """Serialize event to a dict suitable for Redis Pub/Sub."""
        return {
            "event_id": str(self.event_id),
            "session_id": str(self.session_id),
            "event_type": self.event_type,
            "timestamp": self.timestamp.isoformat(),
        }


# ---------------------------------------------------------------------------
# Session lifecycle events
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SessionStarted(DomainEvent):
    """Fired when an interview session transitions to ACTIVE."""

    user_id: uuid.UUID = field(default_factory=uuid.uuid4)
    interview_type: str = ""
    persona_id: str = "default"
    event_type: str = field(default="SessionStarted", init=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(),
            "user_id": str(self.user_id),
            "interview_type": self.interview_type,
            "persona_id": self.persona_id,
        }


@dataclass(frozen=True)
class InterviewCompleted(DomainEvent):
    """Fired when an interview session reaches COMPLETED status."""

    total_turns: int = 0
    overall_score: Optional[float] = None
    event_type: str = field(default="InterviewCompleted", init=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(),
            "total_turns": self.total_turns,
            "overall_score": self.overall_score,
        }


# ---------------------------------------------------------------------------
# Turn events
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AnswerReceived(DomainEvent):
    """Fired when a user's answer transcript is ready."""

    turn_no: int = 0
    transcript: str = ""
    confidence: float = 0.0
    duration_ms: float = 0.0
    event_type: str = field(default="AnswerReceived", init=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(),
            "turn_no": self.turn_no,
            "confidence": self.confidence,
            "duration_ms": self.duration_ms,
            # transcript intentionally omitted from events (PII)
        }


@dataclass(frozen=True)
class QuestionGenerated(DomainEvent):
    """Fired when the AI generates the next interview question."""

    turn_no: int = 0
    question_type: str = ""
    topic: str = ""
    difficulty: str = ""
    event_type: str = field(default="QuestionGenerated", init=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(),
            "turn_no": self.turn_no,
            "question_type": self.question_type,
            "topic": self.topic,
            "difficulty": self.difficulty,
        }


@dataclass(frozen=True)
class TurnCompleted(DomainEvent):
    """Fired when a full Q&A turn is complete."""

    turn_no: int = 0
    event_type: str = field(default="TurnCompleted", init=False)

    def to_dict(self) -> dict[str, Any]:
        return {**super().to_dict(), "turn_no": self.turn_no}


# ---------------------------------------------------------------------------
# Evaluation / Scoring events
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ScoreUpdated(DomainEvent):
    """Fired when a turn's score has been computed (legacy 4-dim scorer)."""

    turn_no: int = 0
    overall_score: float = 0.0
    event_type: str = field(default="ScoreUpdated", init=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(),
            "turn_no": self.turn_no,
            "overall_score": self.overall_score,
        }


@dataclass(frozen=True)
class EvaluationUpdated(DomainEvent):
    """Fired when the Evaluation Engine produces an 8-dimension evaluation."""

    turn_no: int = 0
    overall_score: float = 0.0
    technical_accuracy: float = 0.0
    communication: float = 0.0
    event_type: str = field(default="EvaluationUpdated", init=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(),
            "turn_no": self.turn_no,
            "overall_score": self.overall_score,
            "technical_accuracy": self.technical_accuracy,
            "communication": self.communication,
        }


# ---------------------------------------------------------------------------
# Emotion event
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class EmotionUpdated(DomainEvent):
    """Fired when the Emotion Engine classifies the candidate's emotional state."""

    turn_no: int = 0
    dominant_signal: str = "NEUTRAL"
    confidence: float = 0.0
    nervousness: float = 0.0
    event_type: str = field(default="EmotionUpdated", init=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(),
            "turn_no": self.turn_no,
            "dominant_signal": self.dominant_signal,
            "confidence": self.confidence,
            "nervousness": self.nervousness,
        }


# ---------------------------------------------------------------------------
# Report / Feedback event
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FeedbackGenerated(DomainEvent):
    """Fired when the Feedback Engine finishes generating the interview report."""

    report_id: uuid.UUID = field(default_factory=uuid.uuid4)
    overall_score: float = 0.0
    event_type: str = field(default="FeedbackGenerated", init=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(),
            "report_id": str(self.report_id),
            "overall_score": self.overall_score,
        }


# ---------------------------------------------------------------------------
# Analytics event
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AnalyticsCalculated(DomainEvent):
    """Fired when session analytics have been computed and persisted."""

    event_type: str = field(default="AnalyticsCalculated", init=False)


# ---------------------------------------------------------------------------
# Fast Path event
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FastPathCommandDetected(DomainEvent):
    """Fired when a Fast Path command is detected in the user's transcript."""

    command: str = ""
    turn_no: int = 0
    event_type: str = field(default="FastPathCommandDetected", init=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            **super().to_dict(),
            "command": self.command,
            "turn_no": self.turn_no,
        }


# ---------------------------------------------------------------------------
# Registry (event_type string → class)
# ---------------------------------------------------------------------------

EVENT_REGISTRY: dict[str, type[DomainEvent]] = {
    "SessionStarted": SessionStarted,
    "InterviewCompleted": InterviewCompleted,
    "AnswerReceived": AnswerReceived,
    "QuestionGenerated": QuestionGenerated,
    "TurnCompleted": TurnCompleted,
    "ScoreUpdated": ScoreUpdated,
    "EvaluationUpdated": EvaluationUpdated,
    "EmotionUpdated": EmotionUpdated,
    "FeedbackGenerated": FeedbackGenerated,
    "AnalyticsCalculated": AnalyticsCalculated,
    "FastPathCommandDetected": FastPathCommandDetected,
}
