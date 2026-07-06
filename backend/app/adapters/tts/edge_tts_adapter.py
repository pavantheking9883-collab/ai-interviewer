"""Edge TTS adapter — stub. Full implementation: Phase 16."""
from __future__ import annotations

from typing import AsyncIterator

from app.ports.tts_provider import TTSProvider, VoiceInfo


class EdgeTTSAdapter(TTSProvider):
    """
    Microsoft Edge TTS adapter.
    Uses edge-tts Python library (free, no API key required).
    Supports 400+ neural voices across 100+ languages.
    Streams audio as MP3 chunks sentence-by-sentence.
    """

    def __init__(self, default_voice: str = "en-US-AriaNeural") -> None:
        self._default_voice = default_voice

    async def synthesize(self, text: str, voice_id: str) -> bytes:
        raise NotImplementedError("EdgeTTSAdapter — implemented in Phase 16")

    async def stream_synthesize(
        self, text_stream: AsyncIterator[str], voice_id: str
    ) -> AsyncIterator[bytes]:
        raise NotImplementedError("EdgeTTSAdapter — implemented in Phase 16")
        yield  # noqa

    async def get_available_voices(self) -> list[VoiceInfo]:
        raise NotImplementedError("EdgeTTSAdapter — implemented in Phase 16")

    def supports_streaming(self) -> bool:
        return True

    def get_provider_name(self) -> str:
        return "edge_tts"
