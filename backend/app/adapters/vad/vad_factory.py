"""VAD provider factory."""
from __future__ import annotations

from app.config import VADProviderName, Settings
from app.ports.vad_provider import VADProvider


def create_vad_provider(settings: Settings) -> VADProvider:
    """Return the configured VAD provider instance."""
    if settings.VAD_PROVIDER == VADProviderName.SILERO:
        from app.adapters.vad.silero_vad_adapter import SileroVADAdapter
        return SileroVADAdapter(sensitivity=settings.VAD_SENSITIVITY)
    if settings.VAD_PROVIDER == VADProviderName.WEBRTC:
        from app.adapters.vad.webrtc_vad_adapter import WebRTCVADAdapter
        return WebRTCVADAdapter(sensitivity=settings.VAD_SENSITIVITY)
    raise ValueError(f"Unknown VAD_PROVIDER: {settings.VAD_PROVIDER}")
