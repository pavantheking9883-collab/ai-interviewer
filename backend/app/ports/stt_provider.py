"""
STT (Speech-to-Text) Provider port.

Performance budget (from SDS):
  - First partial transcript: ≤ 500 ms after speech_end
  - Final transcript:          ≤ 1,000 ms after speech_end (CPU), ≤ 800 ms (CUDA)
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import AsyncIterator


@dataclass
class WordTimestamp:
    """Word-level timestamp from STT output (used by Analytics + Emotion Engine)."""
    word: str
    start_ms: float
    end_ms: float
    probability: float


@dataclass
class TranscriptSegment:
    """A timed segment of the full transcript."""
    start_ms: float
    end_ms: float
    text: str
    confidence: float
    words: list[WordTimestamp] = field(default_factory=list)


@dataclass
class Transcript:
    """Complete transcription result for one speech segment."""
    full_text: str
    segments: list[TranscriptSegment]
    language: str
    duration_ms: float
    avg_confidence: float


@dataclass
class TranscriptChunk:
    """Streaming partial transcript chunk."""
    text: str
    is_final: bool
    confidence: float
    timestamp_ms: float
    seq: int = 0


class STTProvider(ABC):
    """Abstract interface for Speech-to-Text providers."""

    @abstractmethod
    async def transcribe(
        self,
        audio: bytes,
        language: str = "en",
        word_timestamps: bool = True,
    ) -> Transcript:
        """
        Transcribe a complete audio segment.

        Args:
            audio: WAV-format PCM16 audio bytes.
            language: BCP-47 language code. Use "auto" for detection.
            word_timestamps: If True, include word-level timing (required
                             by Emotion and Analytics engines).

        Returns:
            Complete Transcript with segments and word timestamps.
        """
        raise NotImplementedError

    @abstractmethod
    async def stream_transcribe(
        self,
        audio_stream: AsyncIterator[bytes],
        language: str = "en",
    ) -> AsyncIterator[TranscriptChunk]:
        """
        Stream partial transcriptions as audio arrives.

        Yields TranscriptChunk objects with is_final=False for partials
        and is_final=True for the definitive result.
        """
        raise NotImplementedError
        yield  # make this an async generator

    @abstractmethod
    def get_model_name(self) -> str:
        """Return the model identifier (e.g. 'faster-whisper-medium')."""
        raise NotImplementedError

    @abstractmethod
    def is_gpu_enabled(self) -> bool:
        """True if running on CUDA GPU."""
        raise NotImplementedError
