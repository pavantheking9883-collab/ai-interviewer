"""
TTS Events - Component 10

Event bus integration for TTS layer.
Publishes events to Phase 6 event system.

Events:
  - SpeechStarted: Speech synthesis started
  - SpeechChunk: Audio chunk generated
  - SpeechCompleted: Speech synthesis completed
  - SpeechCancelled: Speech synthesis cancelled
  - SpeechFailed: Speech synthesis failed
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


class TTSEventType(str, Enum):
    """TTS event types."""

    SPEECH_STARTED = "tts.speech_started"
    SPEECH_CHUNK = "tts.speech_chunk"
    SPEECH_COMPLETED = "tts.speech_completed"
    SPEECH_CANCELLED = "tts.speech_cancelled"
    SPEECH_FAILED = "tts.speech_failed"


@dataclass
class TTSEvent:
    """TTS event structure."""

    event_type: TTSEventType
    session_id: str
    request_id: str
    timestamp: datetime
    payload: Dict[str, Any]

    def to_dict(self) -> dict:
        """Serialize event to dict."""
        return {
            "event_type": self.event_type.value,
            "session_id": self.session_id,
            "request_id": self.request_id,
            "timestamp": self.timestamp.isoformat(),
            "payload": self.payload,
        }


class TTSEventBus:
    """
    Event bus for TTS layer.
    
    Publishes events to Phase 6 infrastructure.
    Supports local subscribers for testing and monitoring.
    """

    def __init__(self):
        # Local subscribers (for testing/monitoring)
        self._subscribers: Dict[TTSEventType, List[Callable]] = {}
        self._lock = asyncio.Lock()
        
        # Future: Integration with Phase 6 event bus
        self._external_publisher: Optional[Callable] = None

    async def publish(
        self,
        event_type: TTSEventType,
        session_id: str,
        request_id: str,
        payload: Dict[str, Any],
    ) -> None:
        """
        Publish an event.
        
        Args:
            event_type: Type of event
            session_id: Interview session ID
            request_id: TTS request ID
            payload: Event-specific data
        """
        event = TTSEvent(
            event_type=event_type,
            session_id=session_id,
            request_id=request_id,
            timestamp=datetime.utcnow(),
            payload=payload,
        )
        
        logger.debug(
            f"TTS event published: {event_type.value} for session {session_id}",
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

    async def _notify_subscribers(self, event: TTSEvent) -> None:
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
        event_type: TTSEventType,
        handler: Callable[[TTSEvent], None],
    ) -> None:
        """Subscribe to an event type."""
        async with self._lock:
            if event_type not in self._subscribers:
                self._subscribers[event_type] = []
            self._subscribers[event_type].append(handler)

    async def unsubscribe(
        self,
        event_type: TTSEventType,
        handler: Callable[[TTSEvent], None],
    ) -> None:
        """Unsubscribe from an event type."""
        async with self._lock:
            if event_type in self._subscribers:
                try:
                    self._subscribers[event_type].remove(handler)
                except ValueError:
                    pass

    def set_external_publisher(self, publisher: Callable[[TTSEvent], None]) -> None:
        """Set external event publisher (Phase 6 integration)."""
        self._external_publisher = publisher

    # Convenience methods for common events

    async def speech_started(
        self,
        session_id: str,
        request_id: str,
        text: str,
        voice_name: str,
    ) -> None:
        """Publish speech started event."""
        await self.publish(
            TTSEventType.SPEECH_STARTED,
            session_id,
            request_id,
            {
                "text_length": len(text),
                "text_preview": text[:100],
                "voice_name": voice_name,
            },
        )

    async def speech_chunk(
        self,
        session_id: str,
        request_id: str,
        sequence: int,
        chunk_size: int,
    ) -> None:
        """Publish speech chunk event."""
        await self.publish(
            TTSEventType.SPEECH_CHUNK,
            session_id,
            request_id,
            {
                "sequence": sequence,
                "chunk_size": chunk_size,
            },
        )

    async def speech_completed(
        self,
        session_id: str,
        request_id: str,
        audio_duration_seconds: float,
        audio_size_bytes: int,
        generation_time_ms: float,
        cached: bool = False,
    ) -> None:
        """Publish speech completed event."""
        await self.publish(
            TTSEventType.SPEECH_COMPLETED,
            session_id,
            request_id,
            {
                "audio_duration_seconds": audio_duration_seconds,
                "audio_size_bytes": audio_size_bytes,
                "generation_time_ms": generation_time_ms,
                "cached": cached,
            },
        )

    async def speech_cancelled(
        self,
        session_id: str,
        request_id: str,
        reason: str = "user_requested",
    ) -> None:
        """Publish speech cancelled event."""
        await self.publish(
            TTSEventType.SPEECH_CANCELLED,
            session_id,
            request_id,
            {"reason": reason},
        )

    async def speech_failed(
        self,
        session_id: str,
        request_id: str,
        error: str,
        retryable: bool = False,
    ) -> None:
        """Publish speech failed event."""
        await self.publish(
            TTSEventType.SPEECH_FAILED,
            session_id,
            request_id,
            {
                "error": error,
                "retryable": retryable,
            },
        )


# Global event bus singleton
_event_bus: Optional[TTSEventBus] = None


def get_event_bus() -> TTSEventBus:
    """Get global TTS event bus singleton."""
    global _event_bus
    if _event_bus is None:
        _event_bus = TTSEventBus()
    return _event_bus


def reset_event_bus() -> None:
    """Reset event bus (useful for testing)."""
    global _event_bus
    _event_bus = None
