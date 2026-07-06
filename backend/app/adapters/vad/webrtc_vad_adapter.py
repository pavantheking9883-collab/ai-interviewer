"""WebRTC VAD adapter — stub. Full implementation: Phase 6."""
from __future__ import annotations

from typing import AsyncIterator

from app.ports.vad_provider import VADProvider, VADResult


class WebRTCVADAdapter(VADProvider):
    """
    WebRTC VAD — CPU-only lightweight fallback.
    Uses py-webrtcvad library. Modes 0–3 (mode 3 = most aggressive).
    """

    def __init__(self, sensitivity: int = 2) -> None:
        self._sensitivity = sensitivity

    async def detect_speech(self, audio_frame: bytes) -> VADResult:
        raise NotImplementedError("WebRTCVADAdapter — implemented in Phase 6")

    async def stream_vad(self, audio_stream: AsyncIterator[bytes]) -> AsyncIterator[VADResult]:
        raise NotImplementedError("WebRTCVADAdapter — implemented in Phase 6")
        yield  # noqa

    def set_sensitivity(self, level: int) -> None:
        self._sensitivity = max(0, min(3, level))

    def reset(self) -> None:
        pass
