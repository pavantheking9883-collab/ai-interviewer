"""
TTS (Text-to-Speech) Provider port.

Performance budget (from SDS):
  - First audio chunk: ≤ 300 ms after text available
  - Complete synthesis: ≤ 1,000 ms
  - Audio must stream without waiting for full synthesis.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import AsyncIterator


@dataclass
class VoiceInfo:
    """Metadata about an available TTS voice."""
    voice_id: str
    display_name: str
    language: str
    gender: str
    style: str = "general"


class TTSProvider(ABC):
    """Abstract interface for Text-to-Speech providers."""

    @abstractmethod
    async def synthesize(self, text: str, voice_id: str) -> bytes:
        """
        Synthesize text to complete audio bytes.

        Used for pre-warming the opening question at session start.
        Returns MP3-encoded audio bytes.
        """
        raise NotImplementedError

    @abstractmethod
    async def stream_synthesize(
        self,
        text_stream: AsyncIterator[str],
        voice_id: str,
    ) -> AsyncIterator[bytes]:
        """
        Stream audio synthesis as tokens arrive from the LLM.

        Buffers tokens until a sentence boundary is detected, then
        synthesizes and yields MP3 audio chunks immediately.
        First chunk must arrive within PERF_TTS_FIRST_CHUNK_MS budget.
        """
        raise NotImplementedError
        yield  # async generator

    @abstractmethod
    async def get_available_voices(self) -> list[VoiceInfo]:
        """Return list of voices supported by this provider."""
        raise NotImplementedError

    @abstractmethod
    def supports_streaming(self) -> bool:
        """True if the provider supports streaming synthesis."""
        raise NotImplementedError

    @abstractmethod
    def get_provider_name(self) -> str:
        """Return provider identifier (e.g. 'edge_tts')."""
        raise NotImplementedError
