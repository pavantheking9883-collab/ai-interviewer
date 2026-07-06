"""Silero VAD adapter — stub. Full implementation: Phase 6."""
from __future__ import annotations

from typing import AsyncIterator

from app.ports.vad_provider import VADProvider, VADResult, VADState


class SileroVADAdapter(VADProvider):
    """
    Silero VAD using ONNX Runtime (no full PyTorch required).
    Model: snakers4/silero-vad (~1 MB ONNX).
    Window: 30 ms frames at 16 kHz = 480 samples.
    Default threshold: 0.5 (configurable via sensitivity).
    Accuracy: ~94% on diverse speech datasets.
    """

    def __init__(self, sensitivity: int = 2) -> None:
        self._sensitivity = sensitivity
        # Phase 6: load ONNX model here

    async def detect_speech(self, audio_frame: bytes) -> VADResult:
        raise NotImplementedError("SileroVADAdapter — implemented in Phase 6")

    async def stream_vad(self, audio_stream: AsyncIterator[bytes]) -> AsyncIterator[VADResult]:
        raise NotImplementedError("SileroVADAdapter — implemented in Phase 6")
        yield  # noqa

    def set_sensitivity(self, level: int) -> None:
        self._sensitivity = max(0, min(3, level))

    def reset(self) -> None:
        pass  # Phase 6: reset ONNX state
