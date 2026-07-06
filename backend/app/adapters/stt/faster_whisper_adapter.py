"""Faster-Whisper STT adapter — stub. Full implementation: Phase 7."""
from __future__ import annotations

from typing import AsyncIterator

from app.ports.stt_provider import STTProvider, Transcript, TranscriptChunk


class FasterWhisperAdapter(STTProvider):
    """
    Faster-Whisper STT adapter using CTranslate2 backend.

    Model loaded once at worker startup.
    Runs on WHISPER_DEVICE (cpu | cuda).
    Word timestamps enabled for Emotion + Analytics engines.
    """

    def __init__(self, model_size: str = "medium", device: str = "cpu") -> None:
        self._model_size = model_size
        self._device = device
        # Phase 7: self._model = WhisperModel(model_size, device=device, ...)

    async def transcribe(
        self, audio: bytes, language: str = "en", word_timestamps: bool = True
    ) -> Transcript:
        raise NotImplementedError("FasterWhisperAdapter — implemented in Phase 7")

    async def stream_transcribe(
        self, audio_stream: AsyncIterator[bytes], language: str = "en"
    ) -> AsyncIterator[TranscriptChunk]:
        raise NotImplementedError("FasterWhisperAdapter — implemented in Phase 7")
        yield  # noqa

    def get_model_name(self) -> str:
        return f"faster-whisper-{self._model_size}"

    def is_gpu_enabled(self) -> bool:
        return self._device == "cuda"
