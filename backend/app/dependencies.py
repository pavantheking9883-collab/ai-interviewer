"""
FastAPI Dependency Injection Container.

This file is the DI wiring layer. It:
  - Provides cached settings
  - Creates and caches provider instances (LLM, STT, TTS, VAD, Storage, Cache, EventBus)
  - Exposes FastAPI Depends() callables for all providers

Clean Architecture compliance:
  - This file is the ONLY place that imports concrete adapters
  - All other files depend on ports (interfaces), not adapters
  - Changing a provider = change this file only

Usage in route handlers:
    @router.post("/interviews")
    async def create_interview(
        llm: LLMProvider = Depends(get_llm_provider),
        settings: Settings = Depends(get_settings),
    ):
        ...
"""
from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from app.config import Settings, get_settings

# Ports (interfaces — the ONLY imports from ports allowed in this file)
from app.ports.cache_provider import CacheProvider
from app.ports.event_bus import EventBus
from app.ports.llm_provider import LLMProvider
from app.ports.storage_provider import StorageProvider
from app.ports.stt_provider import STTProvider
from app.ports.tts_provider import TTSProvider
from app.ports.vad_provider import VADProvider

# Adapter factories (only imports of concrete types in the entire app)
from app.adapters.cache.cache_factory import create_cache_provider
from app.adapters.events.event_bus_factory import create_event_bus
from app.adapters.llm.llm_factory import create_llm_provider
from app.adapters.stt.stt_factory import create_stt_provider
from app.adapters.storage.storage_factory import create_storage_provider
from app.adapters.tts.tts_factory import create_tts_provider
from app.adapters.vad.vad_factory import create_vad_provider


# ─────────────────────────────────────────────────────────────────────────────
# Settings
# ─────────────────────────────────────────────────────────────────────────────
# Re-export for convenience (routes can use either get_settings directly or via DI)
SettingsDep = Annotated[Settings, Depends(get_settings)]


# ─────────────────────────────────────────────────────────────────────────────
# Provider singletons — created once per process, cached via lru_cache
# ─────────────────────────────────────────────────────────────────────────────
@lru_cache(maxsize=1)
def _get_llm_provider_singleton(settings: Settings) -> LLMProvider:
    """Create and cache LLM provider. Selected by LLM_PROVIDER env var."""
    return create_llm_provider(settings)


@lru_cache(maxsize=1)
def _get_stt_provider_singleton(settings: Settings) -> STTProvider:
    """Create and cache STT provider. Selected by STT_PROVIDER env var."""
    return create_stt_provider(settings)


@lru_cache(maxsize=1)
def _get_vad_provider_singleton(settings: Settings) -> VADProvider:
    """Create and cache VAD provider. Selected by VAD_PROVIDER env var."""
    return create_vad_provider(settings)


@lru_cache(maxsize=1)
def _get_tts_provider_singleton(settings: Settings) -> TTSProvider:
    """Create and cache TTS provider. Selected by TTS_PROVIDER env var."""
    return create_tts_provider(settings)


@lru_cache(maxsize=1)
def _get_storage_provider_singleton(settings: Settings) -> StorageProvider:
    """Create and cache storage provider. Selected by STORAGE_PROVIDER env var."""
    return create_storage_provider(settings)


@lru_cache(maxsize=1)
def _get_cache_provider_singleton(settings: Settings) -> CacheProvider:
    """Create and cache cache provider. Backed by Redis in production."""
    return create_cache_provider(settings)


@lru_cache(maxsize=1)
def _get_event_bus_singleton(settings: Settings) -> EventBus:
    """Create and cache event bus. Backed by Redis Pub/Sub in production."""
    return create_event_bus(settings)


# ─────────────────────────────────────────────────────────────────────────────
# FastAPI Depends() callables — use these in route/ws handlers
# ─────────────────────────────────────────────────────────────────────────────
def get_llm_provider(settings: Settings = Depends(get_settings)) -> LLMProvider:
    """Provide the configured LLM provider (Gemini / OpenAI / Ollama)."""
    return _get_llm_provider_singleton(settings)


def get_stt_provider(settings: Settings = Depends(get_settings)) -> STTProvider:
    """Provide the configured STT provider (Faster-Whisper)."""
    return _get_stt_provider_singleton(settings)


def get_vad_provider(settings: Settings = Depends(get_settings)) -> VADProvider:
    """Provide the configured VAD provider (Silero / WebRTC)."""
    return _get_vad_provider_singleton(settings)


def get_tts_provider(settings: Settings = Depends(get_settings)) -> TTSProvider:
    """Provide the configured TTS provider (Edge TTS)."""
    return _get_tts_provider_singleton(settings)


def get_storage_provider(settings: Settings = Depends(get_settings)) -> StorageProvider:
    """Provide the configured storage provider (Local / S3)."""
    return _get_storage_provider_singleton(settings)


def get_cache_provider(settings: Settings = Depends(get_settings)) -> CacheProvider:
    """Provide the configured cache provider (InMemory / Redis)."""
    return _get_cache_provider_singleton(settings)


def get_event_bus(settings: Settings = Depends(get_settings)) -> EventBus:
    """Provide the configured event bus (InMemory / Redis Pub/Sub)."""
    return _get_event_bus_singleton(settings)


# ─────────────────────────────────────────────────────────────────────────────
# Annotated type aliases — for cleaner route signatures
# ─────────────────────────────────────────────────────────────────────────────
LLMDep = Annotated[LLMProvider, Depends(get_llm_provider)]
STTDep = Annotated[STTProvider, Depends(get_stt_provider)]
VADDep = Annotated[VADProvider, Depends(get_vad_provider)]
TTSDep = Annotated[TTSProvider, Depends(get_tts_provider)]
StorageDep = Annotated[StorageProvider, Depends(get_storage_provider)]
CacheDep = Annotated[CacheProvider, Depends(get_cache_provider)]
EventBusDep = Annotated[EventBus, Depends(get_event_bus)]
