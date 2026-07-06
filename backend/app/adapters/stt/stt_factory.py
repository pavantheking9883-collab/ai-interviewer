"""STT provider factory."""
from __future__ import annotations

from app.config import STTProviderName, Settings
from app.ports.stt_provider import STTProvider


def create_stt_provider(settings: Settings) -> STTProvider:
    """Return the configured STT provider instance."""
    if settings.STT_PROVIDER == STTProviderName.FASTER_WHISPER:
        from app.adapters.stt.faster_whisper_adapter import FasterWhisperAdapter
        return FasterWhisperAdapter(
            model_size=settings.WHISPER_MODEL_SIZE.value,
            device=settings.WHISPER_DEVICE.value,
        )
    raise ValueError(f"Unknown STT_PROVIDER: {settings.STT_PROVIDER}")
