"""
VAD (Voice Activity Detection) Provider port.

VAD sits between raw audio ingestion and STT.
It filters silence frames so Faster-Whisper only processes speech,
reducing STT latency by ~40% and eliminating Whisper hallucinations on silence.

Performance budget: ≤ 50 ms overhead per frame.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import AsyncIterator


class VADState(str, Enum):
    """VAD state machine states."""
    SILENCE = "SILENCE"
    SPEECH_ONSET = "SPEECH_ONSET"
    SPEECH = "SPEECH"
    SPEECH_OFFSET = "SPEECH_OFFSET"


@dataclass
class VADResult:
    """Result of processing one audio frame through VAD."""
    is_speech: bool
    confidence: float       # 0.0–1.0 speech probability
    frame_seq: int
    state: VADState = VADState.SILENCE


class VADProvider(ABC):
    """
    Abstract interface for Voice Activity Detection providers.

    Implementations:
      - SileroVADAdapter  (ONNX-based, ~94% accuracy, recommended)
      - WebRTCVADAdapter  (CPU-only lightweight fallback)
    """

    @abstractmethod
    async def detect_speech(self, audio_frame: bytes) -> VADResult:
        """
        Classify a single audio frame as speech or silence.

        Args:
            audio_frame: 30 ms of 16-bit PCM16 mono audio at 16 kHz
                         (= 480 samples = 960 bytes).

        Returns:
            VADResult with is_speech flag and confidence score.
        """
        raise NotImplementedError

    @abstractmethod
    async def stream_vad(
        self, audio_stream: AsyncIterator[bytes]
    ) -> AsyncIterator[VADResult]:
        """
        Process a stream of audio frames, yielding VAD results per frame.

        The implementation is responsible for:
          - Pre-roll (200 ms before speech onset)
          - Post-roll (300 ms after speech offset)
          - State machine transitions
        """
        raise NotImplementedError
        yield  # async generator

    @abstractmethod
    def set_sensitivity(self, level: int) -> None:
        """
        Adjust detection sensitivity.

        Args:
            level: 0 = most aggressive (strict), 3 = most lenient.
        """
        raise NotImplementedError

    @abstractmethod
    def reset(self) -> None:
        """Reset internal state (call between sessions)."""
        raise NotImplementedError
