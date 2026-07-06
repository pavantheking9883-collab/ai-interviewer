"""
Audio Events - Part 8

Defines audio transport events published through the event bus.
Events: AudioStarted, AudioChunkReceived, AudioPaused, AudioResumed, AudioEnded, 
         AudioCancelled, AudioOverflow, AudioTimeout, AudioError
"""

from dataclasses import dataclass
from typing import Any, Optional
from datetime import datetime
from enum import Enum

from app.shared.events import DomainEvent


class AudioEventType(Enum):
    """Audio transport event types."""

    AUDIO_STARTED = "AudioStarted"
    AUDIO_CHUNK_RECEIVED = "AudioChunkReceived"
    AUDIO_PAUSED = "AudioPaused"
    AUDIO_RESUMED = "AudioResumed"
    AUDIO_ENDED = "AudioEnded"
    AUDIO_CANCELLED = "AudioCancelled"
    AUDIO_OVERFLOW = "AudioOverflow"
    AUDIO_TIMEOUT = "AudioTimeout"
    AUDIO_ERROR = "AudioError"
    AUDIO_ACTIVITY_DETECTED = "AudioActivityDetected"


@dataclass
class AudioStartedEvent(DomainEvent):
    """Published when audio stream starts."""

    stream_id: str
    session_id: str
    user_id: str
    codec: str
    sample_rate: int
    channels: int
    bit_depth: int

    def __init__(
        self,
        stream_id: str,
        session_id: str,
        user_id: str,
        codec: str,
        sample_rate: int,
        channels: int,
        bit_depth: int,
    ):
        super().__init__(
            event_type=AudioEventType.AUDIO_STARTED.value,
            aggregate_id=stream_id,
        )
        self.stream_id = stream_id
        self.session_id = session_id
        self.user_id = user_id
        self.codec = codec
        self.sample_rate = sample_rate
        self.channels = channels
        self.bit_depth = bit_depth


@dataclass
class AudioChunkReceivedEvent(DomainEvent):
    """Published when audio chunk is received and buffered."""

    stream_id: str
    session_id: str
    size_bytes: int
    sequence_number: int
    timestamp_ms: int

    def __init__(
        self,
        stream_id: str,
        session_id: str,
        size_bytes: int,
        sequence_number: int,
        timestamp_ms: int,
    ):
        super().__init__(
            event_type=AudioEventType.AUDIO_CHUNK_RECEIVED.value,
            aggregate_id=stream_id,
        )
        self.stream_id = stream_id
        self.session_id = session_id
        self.size_bytes = size_bytes
        self.sequence_number = sequence_number
        self.timestamp_ms = timestamp_ms


@dataclass
class AudioPausedEvent(DomainEvent):
    """Published when audio stream is paused."""

    stream_id: str
    session_id: str
    reason: Optional[str] = None

    def __init__(self, stream_id: str, session_id: str, reason: Optional[str] = None):
        super().__init__(
            event_type=AudioEventType.AUDIO_PAUSED.value,
            aggregate_id=stream_id,
        )
        self.stream_id = stream_id
        self.session_id = session_id
        self.reason = reason


@dataclass
class AudioResumedEvent(DomainEvent):
    """Published when audio stream is resumed."""

    stream_id: str
    session_id: str

    def __init__(self, stream_id: str, session_id: str):
        super().__init__(
            event_type=AudioEventType.AUDIO_RESUMED.value,
            aggregate_id=stream_id,
        )
        self.stream_id = stream_id
        self.session_id = session_id


@dataclass
class AudioEndedEvent(DomainEvent):
    """Published when audio stream ends normally."""

    stream_id: str
    session_id: str
    duration_ms: float
    total_bytes: int
    total_frames: int
    average_latency_ms: float
    packet_loss_rate: float

    def __init__(
        self,
        stream_id: str,
        session_id: str,
        duration_ms: float,
        total_bytes: int,
        total_frames: int,
        average_latency_ms: float,
        packet_loss_rate: float,
    ):
        super().__init__(
            event_type=AudioEventType.AUDIO_ENDED.value,
            aggregate_id=stream_id,
        )
        self.stream_id = stream_id
        self.session_id = session_id
        self.duration_ms = duration_ms
        self.total_bytes = total_bytes
        self.total_frames = total_frames
        self.average_latency_ms = average_latency_ms
        self.packet_loss_rate = packet_loss_rate


@dataclass
class AudioCancelledEvent(DomainEvent):
    """Published when audio stream is cancelled."""

    stream_id: str
    session_id: str
    reason: str

    def __init__(self, stream_id: str, session_id: str, reason: str):
        super().__init__(
            event_type=AudioEventType.AUDIO_CANCELLED.value,
            aggregate_id=stream_id,
        )
        self.stream_id = stream_id
        self.session_id = session_id
        self.reason = reason


@dataclass
class AudioOverflowEvent(DomainEvent):
    """Published when buffer overflow occurs."""

    stream_id: str
    session_id: str
    buffer_size: int
    buffer_capacity: int

    def __init__(
        self,
        stream_id: str,
        session_id: str,
        buffer_size: int,
        buffer_capacity: int,
    ):
        super().__init__(
            event_type=AudioEventType.AUDIO_OVERFLOW.value,
            aggregate_id=stream_id,
        )
        self.stream_id = stream_id
        self.session_id = session_id
        self.buffer_size = buffer_size
        self.buffer_capacity = buffer_capacity


@dataclass
class AudioTimeoutEvent(DomainEvent):
    """Published when stream times out."""

    stream_id: str
    session_id: str
    timeout_sec: float

    def __init__(self, stream_id: str, session_id: str, timeout_sec: float):
        super().__init__(
            event_type=AudioEventType.AUDIO_TIMEOUT.value,
            aggregate_id=stream_id,
        )
        self.stream_id = stream_id
        self.session_id = session_id
        self.timeout_sec = timeout_sec


@dataclass
class AudioErrorEvent(DomainEvent):
    """Published when an error occurs."""

    stream_id: str
    session_id: str
    error_code: str
    error_message: str

    def __init__(
        self,
        stream_id: str,
        session_id: str,
        error_code: str,
        error_message: str,
    ):
        super().__init__(
            event_type=AudioEventType.AUDIO_ERROR.value,
            aggregate_id=stream_id,
        )
        self.stream_id = stream_id
        self.session_id = session_id
        self.error_code = error_code
        self.error_message = error_message


@dataclass
class AudioActivityDetectedEvent(DomainEvent):
    """Published when voice activity is detected."""

    stream_id: str
    session_id: str
    activity_state: str  # "silence", "speech", "uncertain"
    confidence: float

    def __init__(
        self,
        stream_id: str,
        session_id: str,
        activity_state: str,
        confidence: float,
    ):
        super().__init__(
            event_type=AudioEventType.AUDIO_ACTIVITY_DETECTED.value,
            aggregate_id=stream_id,
        )
        self.stream_id = stream_id
        self.session_id = session_id
        self.activity_state = activity_state
        self.confidence = confidence


class AudioEventBus:
    """
    Adapter for publishing audio transport events.
    Bridges audio pipeline events to the domain event bus.
    """

    def __init__(self, event_bus: Any):
        """Initialize with domain event bus."""
        self.event_bus = event_bus

    async def publish_audio_started(
        self,
        stream_id: str,
        session_id: str,
        user_id: str,
        codec: str,
        sample_rate: int,
        channels: int,
        bit_depth: int,
    ) -> None:
        """Publish AudioStarted event."""
        event = AudioStartedEvent(
            stream_id=stream_id,
            session_id=session_id,
            user_id=user_id,
            codec=codec,
            sample_rate=sample_rate,
            channels=channels,
            bit_depth=bit_depth,
        )
        await self.event_bus.publish(f"audio:{stream_id}", event)

    async def publish_chunk_received(
        self,
        stream_id: str,
        session_id: str,
        size_bytes: int,
        sequence_number: int,
        timestamp_ms: int,
    ) -> None:
        """Publish AudioChunkReceived event."""
        event = AudioChunkReceivedEvent(
            stream_id=stream_id,
            session_id=session_id,
            size_bytes=size_bytes,
            sequence_number=sequence_number,
            timestamp_ms=timestamp_ms,
        )
        await self.event_bus.publish(f"audio:{stream_id}", event)

    async def publish_audio_paused(
        self, stream_id: str, session_id: str, reason: Optional[str] = None
    ) -> None:
        """Publish AudioPaused event."""
        event = AudioPausedEvent(
            stream_id=stream_id,
            session_id=session_id,
            reason=reason,
        )
        await self.event_bus.publish(f"audio:{stream_id}", event)

    async def publish_audio_resumed(
        self, stream_id: str, session_id: str
    ) -> None:
        """Publish AudioResumed event."""
        event = AudioResumedEvent(
            stream_id=stream_id,
            session_id=session_id,
        )
        await self.event_bus.publish(f"audio:{stream_id}", event)

    async def publish_audio_ended(
        self,
        stream_id: str,
        session_id: str,
        duration_ms: float,
        total_bytes: int,
        total_frames: int,
        average_latency_ms: float,
        packet_loss_rate: float,
    ) -> None:
        """Publish AudioEnded event."""
        event = AudioEndedEvent(
            stream_id=stream_id,
            session_id=session_id,
            duration_ms=duration_ms,
            total_bytes=total_bytes,
            total_frames=total_frames,
            average_latency_ms=average_latency_ms,
            packet_loss_rate=packet_loss_rate,
        )
        await self.event_bus.publish(f"audio:{stream_id}", event)

    async def publish_audio_cancelled(
        self, stream_id: str, session_id: str, reason: str
    ) -> None:
        """Publish AudioCancelled event."""
        event = AudioCancelledEvent(
            stream_id=stream_id,
            session_id=session_id,
            reason=reason,
        )
        await self.event_bus.publish(f"audio:{stream_id}", event)

    async def publish_audio_overflow(
        self,
        stream_id: str,
        session_id: str,
        buffer_size: int,
        buffer_capacity: int,
    ) -> None:
        """Publish AudioOverflow event."""
        event = AudioOverflowEvent(
            stream_id=stream_id,
            session_id=session_id,
            buffer_size=buffer_size,
            buffer_capacity=buffer_capacity,
        )
        await self.event_bus.publish(f"audio:{stream_id}", event)

    async def publish_audio_timeout(
        self, stream_id: str, session_id: str, timeout_sec: float
    ) -> None:
        """Publish AudioTimeout event."""
        event = AudioTimeoutEvent(
            stream_id=stream_id,
            session_id=session_id,
            timeout_sec=timeout_sec,
        )
        await self.event_bus.publish(f"audio:{stream_id}", event)

    async def publish_audio_error(
        self,
        stream_id: str,
        session_id: str,
        error_code: str,
        error_message: str,
    ) -> None:
        """Publish AudioError event."""
        event = AudioErrorEvent(
            stream_id=stream_id,
            session_id=session_id,
            error_code=error_code,
            error_message=error_message,
        )
        await self.event_bus.publish(f"audio:{stream_id}", event)

    async def publish_activity_detected(
        self,
        stream_id: str,
        session_id: str,
        activity_state: str,
        confidence: float,
    ) -> None:
        """Publish AudioActivityDetected event."""
        event = AudioActivityDetectedEvent(
            stream_id=stream_id,
            session_id=session_id,
            activity_state=activity_state,
            confidence=confidence,
        )
        await self.event_bus.publish(f"audio:{stream_id}", event)
