"""
Interview Event Bus - Component 13

Publishes interview orchestration events to Phase 6 event system.

Events:
  - InterviewStarted
  - QuestionAsked
  - AnswerReceived
  - FollowUpRequested
  - TopicChanged
  - DifficultyChanged
  - InterviewPaused
  - InterviewResumed
  - InterviewCompleted
  - InterviewCancelled
  - InterviewFailed
  - EvaluationTriggered
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import asdict, dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


class InterviewEventType(str, Enum):
    """All interview orchestration event types."""

    INTERVIEW_STARTED = "interview.started"
    QUESTION_ASKED = "interview.question_asked"
    ANSWER_RECEIVED = "interview.answer_received"
    FOLLOWUP_REQUESTED = "interview.followup_requested"
    TOPIC_CHANGED = "interview.topic_changed"
    DIFFICULTY_CHANGED = "interview.difficulty_changed"
    INTERVIEW_PAUSED = "interview.paused"
    INTERVIEW_RESUMED = "interview.resumed"
    INTERVIEW_COMPLETED = "interview.completed"
    INTERVIEW_CANCELLED = "interview.cancelled"
    INTERVIEW_FAILED = "interview.failed"
    EVALUATION_TRIGGERED = "interview.evaluation_triggered"


@dataclass
class InterviewEvent:
    """Base event structure."""

    event_type: InterviewEventType
    session_id: str
    timestamp: datetime
    payload: Dict[str, Any]

    def to_dict(self) -> dict:
        """Serialize event to dict."""
        return {
            "event_type": self.event_type.value,
            "session_id": self.session_id,
            "timestamp": self.timestamp.isoformat(),
            "payload": self.payload,
        }


class InterviewEventBus:
    """
    Event bus for interview orchestration.
    
    Publishes events to Phase 6 infrastructure.
    Supports local subscribers for testing and monitoring.
    """

    def __init__(self) -> None:
        # Local subscribers (for testing/monitoring)
        self._subscribers: Dict[InterviewEventType, List[Callable]] = {}
        self._lock = asyncio.Lock()
        
        # Future: Integration with Phase 6 event bus
        self._external_publisher: Optional[Callable] = None

    async def publish(
        self,
        event_type: InterviewEventType,
        session_id: str,
        payload: Dict[str, Any],
    ) -> None:
        """
        Publish an event.
        
        Args:
            event_type: Type of event
            session_id: Interview session ID
            payload: Event-specific data
        """
        event = InterviewEvent(
            event_type=event_type,
            session_id=session_id,
            timestamp=datetime.utcnow(),
            payload=payload,
        )
        
        logger.info(
            f"Event published: {event_type.value} for session {session_id}",
            extra={"event": event.to_dict()},
        )
        
        # Notify local subscribers
        await self._notify_subscribers(event)
        
        # Publish to external system (Phase 6)
        if self._external_publisher:
            try:
                await self._external_publisher(event)
            except Exception as e:
                logger.error(f"Failed to publish to external bus: {e}")

    async def _notify_subscribers(self, event: InterviewEvent) -> None:
        """Notify all subscribers for this event type."""
        async with self._lock:
            handlers = self._subscribers.get(event.event_type, [])
        
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(event)
                else:
                    handler(event)
            except Exception as e:
                logger.error(f"Subscriber error for {event.event_type}: {e}")

    async def subscribe(
        self,
        event_type: InterviewEventType,
        handler: Callable[[InterviewEvent], None],
    ) -> None:
        """Subscribe to an event type."""
        async with self._lock:
            if event_type not in self._subscribers:
                self._subscribers[event_type] = []
            self._subscribers[event_type].append(handler)

    async def unsubscribe(
        self,
        event_type: InterviewEventType,
        handler: Callable[[InterviewEvent], None],
    ) -> None:
        """Unsubscribe from an event type."""
        async with self._lock:
            if event_type in self._subscribers:
                try:
                    self._subscribers[event_type].remove(handler)
                except ValueError:
                    pass

    def set_external_publisher(self, publisher: Callable[[InterviewEvent], None]) -> None:
        """Set external event publisher (Phase 6 integration)."""
        self._external_publisher = publisher

    # Convenience methods for common events

    async def interview_started(
        self,
        session_id: str,
        interview_type: str,
        total_topics: int,
    ) -> None:
        """Publish interview started event."""
        await self.publish(
            InterviewEventType.INTERVIEW_STARTED,
            session_id,
            {
                "interview_type": interview_type,
                "total_topics": total_topics,
            },
        )

    async def question_asked(
        self,
        session_id: str,
        question: str,
        topic: str,
        difficulty: str,
    ) -> None:
        """Publish question asked event."""
        await self.publish(
            InterviewEventType.QUESTION_ASKED,
            session_id,
            {
                "question": question,
                "topic": topic,
                "difficulty": difficulty,
            },
        )

    async def answer_received(
        self,
        session_id: str,
        answer: str,
        duration_seconds: float,
    ) -> None:
        """Publish answer received event."""
        await self.publish(
            InterviewEventType.ANSWER_RECEIVED,
            session_id,
            {
                "answer": answer,
                "duration_seconds": duration_seconds,
            },
        )

    async def followup_requested(
        self,
        session_id: str,
        followup_type: str,
        reason: str,
    ) -> None:
        """Publish follow-up requested event."""
        await self.publish(
            InterviewEventType.FOLLOWUP_REQUESTED,
            session_id,
            {
                "followup_type": followup_type,
                "reason": reason,
            },
        )

    async def topic_changed(
        self,
        session_id: str,
        from_topic: Optional[str],
        to_topic: str,
    ) -> None:
        """Publish topic changed event."""
        await self.publish(
            InterviewEventType.TOPIC_CHANGED,
            session_id,
            {
                "from_topic": from_topic,
                "to_topic": to_topic,
            },
        )

    async def difficulty_changed(
        self,
        session_id: str,
        from_difficulty: str,
        to_difficulty: str,
        reason: str,
    ) -> None:
        """Publish difficulty changed event."""
        await self.publish(
            InterviewEventType.DIFFICULTY_CHANGED,
            session_id,
            {
                "from_difficulty": from_difficulty,
                "to_difficulty": to_difficulty,
                "reason": reason,
            },
        )

    async def interview_paused(self, session_id: str, reason: str) -> None:
        """Publish interview paused event."""
        await self.publish(
            InterviewEventType.INTERVIEW_PAUSED,
            session_id,
            {"reason": reason},
        )

    async def interview_resumed(self, session_id: str) -> None:
        """Publish interview resumed event."""
        await self.publish(
            InterviewEventType.INTERVIEW_RESUMED,
            session_id,
            {},
        )

    async def interview_completed(
        self,
        session_id: str,
        total_questions: int,
        total_topics: int,
        duration_minutes: float,
    ) -> None:
        """Publish interview completed event."""
        await self.publish(
            InterviewEventType.INTERVIEW_COMPLETED,
            session_id,
            {
                "total_questions": total_questions,
                "total_topics": total_topics,
                "duration_minutes": duration_minutes,
            },
        )

    async def interview_cancelled(self, session_id: str, reason: str) -> None:
        """Publish interview cancelled event."""
        await self.publish(
            InterviewEventType.INTERVIEW_CANCELLED,
            session_id,
            {"reason": reason},
        )

    async def interview_failed(self, session_id: str, error: str) -> None:
        """Publish interview failed event."""
        await self.publish(
            InterviewEventType.INTERVIEW_FAILED,
            session_id,
            {"error": error},
        )

    async def evaluation_triggered(
        self,
        session_id: str,
        trigger_reason: str,
    ) -> None:
        """Publish evaluation triggered event."""
        await self.publish(
            InterviewEventType.EVALUATION_TRIGGERED,
            session_id,
            {"trigger_reason": trigger_reason},
        )


# Global event bus singleton
_event_bus: Optional[InterviewEventBus] = None


def get_event_bus() -> InterviewEventBus:
    """Return the global interview event bus."""
    global _event_bus
    if _event_bus is None:
        _event_bus = InterviewEventBus()
    return _event_bus
