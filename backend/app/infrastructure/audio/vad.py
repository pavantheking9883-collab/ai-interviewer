"""
Voice Activity Detection Interface - Part 6

Abstraction interface for VAD without implementation.
Designed for future integration of Silero VAD, WebRTC VAD, or other providers.
"""

from abc import ABC, abstractmethod
from enum import Enum
from dataclasses import dataclass
from typing import Optional


class ActivityState(Enum):
    """Voice activity states."""

    SILENCE = "silence"  # No speech detected
    SPEECH = "speech"  # Speech detected
    UNCERTAIN = "uncertain"  # Ambiguous (transition zone)


@dataclass
class VADResult:
    """Result of VAD processing on an audio chunk."""

    state: ActivityState
    confidence: float  # 0.0 to 1.0
    start_sample: int  # Sample index where activity started
    end_sample: int  # Sample index where activity ended
    is_final: bool  # True if result is final, False if preliminary


class IVADService(ABC):
    """
    Abstract interface for Voice Activity Detection.
    Implementations detect speech in audio streams.
    """

    @abstractmethod
    async def start(self, sample_rate: int, channels: int) -> None:
        """
        Initialize VAD for a stream.

        Args:
            sample_rate: Audio sample rate in Hz
            channels: Number of audio channels

        Raises:
            ValueError: If parameters not supported
        """
        pass

    @abstractmethod
    async def stop(self) -> None:
        """Stop VAD processing and cleanup resources."""
        pass

    @abstractmethod
    async def process_chunk(self, audio_chunk: bytes) -> VADResult:
        """
        Process an audio chunk for voice activity.

        Args:
            audio_chunk: Raw audio data (PCM format)

        Returns:
            VADResult with activity state and confidence

        Raises:
            RuntimeError: If VAD not started or processing error
        """
        pass

    @abstractmethod
    async def reset(self) -> None:
        """Reset VAD state (e.g., for pause/resume)."""
        pass

    @abstractmethod
    async def is_running(self) -> bool:
        """Check if VAD service is running."""
        pass

    @abstractmethod
    async def get_latency_ms(self) -> float:
        """Get average processing latency in milliseconds."""
        pass


class VADServiceStub(IVADService):
    """
    Stub implementation of VAD for testing.
    Always returns SPEECH activity (no actual detection).
    """

    def __init__(self):
        """Initialize stub VAD."""
        self._running = False
        self._sample_rate = 16000
        self._channels = 1
        self._chunk_count = 0

    async def start(self, sample_rate: int, channels: int) -> None:
        """Start stub VAD."""
        self._sample_rate = sample_rate
        self._channels = channels
        self._running = True

    async def stop(self) -> None:
        """Stop stub VAD."""
        self._running = False

    async def process_chunk(self, audio_chunk: bytes) -> VADResult:
        """Process chunk (stub: always returns SPEECH)."""
        if not self._running:
            raise RuntimeError("VAD not started")

        self._chunk_count += 1

        # Stub: assume speech activity
        # In real implementation, this would analyze audio
        return VADResult(
            state=ActivityState.SPEECH,
            confidence=0.95,
            start_sample=0,
            end_sample=len(audio_chunk) // 2,  # Assuming 16-bit samples
            is_final=False,
        )

    async def reset(self) -> None:
        """Reset stub VAD."""
        self._chunk_count = 0

    async def is_running(self) -> bool:
        """Check if running."""
        return self._running

    async def get_latency_ms(self) -> float:
        """Get stub latency."""
        return 5.0  # Simulated 5ms latency
