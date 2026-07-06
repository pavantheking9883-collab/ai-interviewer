"""
Text-to-Speech (TTS) Layer - Phase 12

Production-grade speech synthesis infrastructure.
Converts text from Phase 11 Interview Orchestration to natural speech.

Main Components:
  - SpeechService: Main TTS API
  - EdgeTTSProvider: Microsoft Edge TTS implementation
  - VoiceManager: Voice discovery and management
  - AudioCache: LRU caching with TTL
  - AudioStreamer: Streaming with flow control
  - VoicePersonaManager: Interviewer personas
  - Metrics & Performance monitoring
  - Event bus integration

Usage:
    from app.infrastructure.tts import (
        SpeechService,
        SpeechRequest,
        get_speech_service,
    )
    
    service = get_speech_service()
    await service.initialize()
    
    request = SpeechRequest(
        session_id="session-123",
        text="What is your experience with Python?",
    )
    
    response = await service.synthesize(request)
    # response.audio_data contains MP3 audio bytes
"""

# Configuration
from .config import TTSConfig, get_tts_config, reset_config

# Models
from .models import (
    AudioChunk,
    AudioFormat,
    AudioMetadata,
    PersonaVoiceProfile,
    SpeechRequest,
    SpeechResponse,
    SpeechState,
    TTSError,
    TTSHealth,
    TTSMetrics,
    VoiceGender,
    VoiceProfile,
    VoiceProvider,
    VoiceStyle,
)

# Exceptions
from .exceptions import (
    CacheError,
    InvalidSSMLError,
    ProviderConnectionError,
    RateLimitError,
    StreamingError,
    SynthesisError,
    TimeoutError,
    TTSException,
    VoiceNotFoundError,
)

# Core Components
from .audio_cache import AudioCache, get_audio_cache, reset_audio_cache
from .audio_streamer import (
    AudioStreamer,
    StreamManager,
    StreamState,
    get_stream_manager,
)
from .edge_tts_provider import EdgeTTSProvider
from .speech_service import SpeechService, get_speech_service, reset_speech_service
from .voice_manager import VoiceManager, get_voice_manager, reset_voice_manager
from .voice_persona import (
    PersonaType,
    VoicePersonaManager,
    get_persona_manager,
    reset_persona_manager,
)

# Monitoring
from .events import TTSEvent, TTSEventBus, TTSEventType, get_event_bus, reset_event_bus
from .metrics import TTSMetricsCollector, get_metrics_collector, reset_metrics_collector
from .performance import (
    PerformanceSnapshot,
    TTSPerformanceMonitor,
    get_performance_monitor,
    reset_performance_monitor,
)

# Integration
from .websocket_stream import (
    WebSocketAudioStream,
    WebSocketStreamManager,
    get_ws_stream_manager,
    reset_ws_stream_manager,
)

__all__ = [
    # Configuration
    "TTSConfig",
    "get_tts_config",
    "reset_config",
    # Models
    "AudioChunk",
    "AudioFormat",
    "AudioMetadata",
    "SpeechRequest",
    "SpeechResponse",
    "SpeechState",
    "TTSError",
    "TTSHealth",
    "TTSMetrics",
    "VoiceGender",
    "VoiceProfile",
    "VoiceProvider",
    "VoiceStyle",
    "PersonaVoiceProfile",
    # Exceptions
    "CacheError",
    "InvalidSSMLError",
    "ProviderConnectionError",
    "RateLimitError",
    "StreamingError",
    "SynthesisError",
    "TimeoutError",
    "TTSException",
    "VoiceNotFoundError",
    # Core Components
    "AudioCache",
    "get_audio_cache",
    "reset_audio_cache",
    "AudioStreamer",
    "StreamManager",
    "StreamState",
    "get_stream_manager",
    "EdgeTTSProvider",
    "SpeechService",
    "get_speech_service",
    "reset_speech_service",
    "VoiceManager",
    "get_voice_manager",
    "reset_voice_manager",
    "PersonaType",
    "VoicePersonaManager",
    "get_persona_manager",
    "reset_persona_manager",
    # Monitoring
    "TTSEvent",
    "TTSEventBus",
    "TTSEventType",
    "get_event_bus",
    "reset_event_bus",
    "TTSMetricsCollector",
    "get_metrics_collector",
    "reset_metrics_collector",
    "PerformanceSnapshot",
    "TTSPerformanceMonitor",
    "get_performance_monitor",
    "reset_performance_monitor",
    # Integration
    "WebSocketAudioStream",
    "WebSocketStreamManager",
    "get_ws_stream_manager",
    "reset_ws_stream_manager",
]
