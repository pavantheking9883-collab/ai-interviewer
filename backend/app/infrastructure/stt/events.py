"""
STT Events - Component 9

Event integration with Phase 6 event bus.
Publishes recognition events for consumption by other layers.

Events:
  - RecognitionStartedEvent
  - RecognitionCompletedEvent
  - RecognitionFailedEvent
  - TranscriptReadyEvent
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum

logger = logging.getLogger(__name__)


class RecognitionEventType(str, Enum):
    """Recognition event types."""
    STARTED = "recognition.started"
    COMPLETED = "recognition.completed"
    FAILED = "recognition.failed"
    TRANSCRIPT_READY = "transcript.ready"


@dataclass
class RecognitionStartedEvent:
    """Raised when recognition starts."""
    
    stream_id: str
    session_id: str
    segment_id: str
    timestamp: datetime = field(default_factory=datetime.now)
    event_type: str = RecognitionEventType.STARTED.value

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "event_type": self.event_type,
            "stream_id": self.stream_id,
            "session_id": self.session_id,
            "segment_id": self.segment_id,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class RecognitionCompletedEvent:
    """Raised when recognition completes."""
    
    stream_id: str
    session_id: str
    segment_id: str
    processing_time_ms: float
    confidence: float
    timestamp: datetime = field(default_factory=datetime.now)
    event_type: str = RecognitionEventType.COMPLETED.value

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "event_type": self.event_type,
            "stream_id": self.stream_id,
            "session_id": self.session_id,
            "segment_id": self.segment_id,
            "processing_time_ms": self.processing_time_ms,
            "confidence": self.confidence,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class RecognitionFailedEvent:
    """Raised when recognition fails."""
    
    stream_id: str
    session_id: str
    segment_id: str
    error_code: str
    error_message: str
    is_retryable: bool = True
    timestamp: datetime = field(default_factory=datetime.now)
    event_type: str = RecognitionEventType.FAILED.value

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "event_type": self.event_type,
            "stream_id": self.stream_id,
            "session_id": self.session_id,
            "segment_id": self.segment_id,
            "error_code": self.error_code,
            "error_message": self.error_message,
            "is_retryable": self.is_retryable,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class TranscriptReadyEvent:
    """Raised when transcript is ready for consumption."""
    
    stream_id: str
    session_id: str
    segment_id: str
    transcript_id: str
    text: str
    language: str
    confidence: float
    word_count: int
    processing_time_ms: float
    timestamp: datetime = field(default_factory=datetime.now)
    event_type: str = RecognitionEventType.TRANSCRIPT_READY.value

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "event_type": self.event_type,
            "stream_id": self.stream_id,
            "session_id": self.session_id,
            "segment_id": self.segment_id,
            "transcript_id": self.transcript_id,
            "text": self.text,
            "language": self.language,
            "confidence": self.confidence,
            "word_count": self.word_count,
            "processing_time_ms": self.processing_time_ms,
            "timestamp": self.timestamp.isoformat(),
        }


class STTEventBus:
    """
    Adapter for Phase 6 event bus integration.
    Publishes STT events for consumption by other layers.
    """

    def __init__(self, event_bus: Optional[Any] = None):
        """Initialize event bus adapter."""
        self._event_bus = event_bus
        self._callbacks = {}

    async def publish_recognition_started(
        self,
        stream_id: str,
        session_id: str,
        segment_id: str,
    ) -> None:
        """Publish recognition started event."""
        event = RecognitionStartedEvent(
            stream_id=stream_id,
            session_id=session_id,
            segment_id=segment_id,
        )

        if self._event_bus:
            try:
                await self._event_bus.publish(
                    event.event_type,
                    event.to_dict(),
                )
            except Exception as e:
                logger.error(f"Error publishing event: {e}")

        logger.debug(f"RecognitionStarted: {segment_id}")

    async def publish_recognition_completed(
        self,
        stream_id: str,
        session_id: str,
        segment_id: str,
        processing_time_ms: float,
        confidence: float,
    ) -> None:
        """Publish recognition completed event."""
        event = RecognitionCompletedEvent(
            stream_id=stream_id,
            session_id=session_id,
            segment_id=segment_id,
            processing_time_ms=processing_time_ms,
            confidence=confidence,
        )

        if self._event_bus:
            try:
                await self._event_bus.publish(
                    event.event_type,
                    event.to_dict(),
                )
            except Exception as e:
                logger.error(f"Error publishing event: {e}")

        logger.debug(f"RecognitionCompleted: {segment_id}")

    async def publish_recognition_failed(
        self,
        stream_id: str,
        session_id: str,
        segment_id: str,
        error_code: str,
        error_message: str,
        is_retryable: bool = True,
    ) -> None:
        """Publish recognition failed event."""
        event = RecognitionFailedEvent(
            stream_id=stream_id,
            session_id=session_id,
            segment_id=segment_id,
            error_code=error_code,
            error_message=error_message,
            is_retryable=is_retryable,
        )

        if self._event_bus:
            try:
                await self._event_bus.publish(
                    event.event_type,
                    event.to_dict(),
                )
            except Exception as e:
                logger.error(f"Error publishing event: {e}")

        logger.error(f"RecognitionFailed: {segment_id} - {error_code}")

    async def publish_transcript_ready(
        self,
        stream_id: str,
        session_id: str,
        segment_id: str,
        transcript_id: str,
        text: str,
        language: str,
        confidence: float,
        word_count: int,
        processing_time_ms: float,
    ) -> None:
        """Publish transcript ready event."""
        event = TranscriptReadyEvent(
            stream_id=stream_id,
            session_id=session_id,
            segment_id=segment_id,
            transcript_id=transcript_id,
            text=text,
            language=language,
            confidence=confidence,
            word_count=word_count,
            processing_time_ms=processing_time_ms,
        )

        if self._event_bus:
            try:
                await self._event_bus.publish(
                    event.event_type,
                    event.to_dict(),
                )
            except Exception as e:
                logger.error(f"Error publishing event: {e}")

        logger.info(f"TranscriptReady: {segment_id}")


# Global event bus
_stt_event_bus: Optional[STTEventBus] = None


def get_stt_event_bus(event_bus: Optional[Any] = None) -> STTEventBus:
    """Get global STT event bus."""
    global _stt_event_bus
    if _stt_event_bus is None:
        _stt_event_bus = STTEventBus(event_bus)
    return _stt_event_bus


def set_stt_event_bus(event_bus: STTEventBus) -> None:
    """Set global STT event bus."""
    global _stt_event_bus
    _stt_event_bus = event_bus
