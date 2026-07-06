"""TTS provider factory."""
from __future__ import annotations

from app.config import TTSProviderName, Settings
from app.ports.tts_provider import TTSProvider


def create_tts_provider(settings: Settings) -> TTSProvider:
    """Return the configured TTS provider instance."""
    if settings.TTS_PROVIDER == TTSProviderName.EDGE_TTS:
        from app.adapters.tts.edge_tts_adapter import EdgeTTSAdapter
        return EdgeTTSAdapter(default_voice=settings.EDGE_TTS_DEFAULT_VOICE)
    raise ValueError(f"Unknown TTS_PROVIDER: {settings.TTS_PROVIDER}")
