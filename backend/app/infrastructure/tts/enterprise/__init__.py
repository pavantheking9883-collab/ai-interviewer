"""
TTS Enterprise Features - FAANG-Level Upgrade

This package contains enterprise-grade enhancements for Phase 12 TTS.
All features are backward compatible with existing APIs.

Enterprise Features:
  1. True Low-Latency Streaming (<150ms TTFB)
  2. Barge-in / Interruption Management
  3. Smart SSML Engine
  4. Emotion-Adaptive Speech
  5. Dynamic Persona Selection
  6. Pre-generated Audio Cache
  7. Redis Multi-tier Cache
  8. Audio Format Optimization
  9. Pronunciation Dictionary
  10. Multi-language Support
  11. Audio Timestamps
  12. Thinking Audio (LLM delays)
  13. Intelligent Retry Engine
  14. Advanced Metrics
  15. Observability (OpenTelemetry)
  16. Security & Validation
  17. Load Testing Framework

Performance Targets:
  - TTFB: <150ms
  - Chunk Latency: <15ms
  - Concurrent Interviews: 5000+
  - Test Coverage: 95%+
"""

from .streaming_engine import LowLatencyStreamEngine, StreamPool, get_stream_pool
from .interruption_manager import InterruptionManager, InterruptionRegistry, get_interruption_registry
from .ssml_engine import SmartSSMLEngine, get_ssml_engine
from .emotion_engine import EmotionEngine, EmotionType, InterviewContext, get_emotion_engine
from .persona_selector import PersonaSelector, PersonaType, get_persona_selector
from .pregenerator import PregeneratorManager, get_pregenerator_manager
from .redis_cache import MultiTierCache, get_multi_tier_cache
from .audio_optimizer import AudioOptimizer, AudioCodec, get_audio_optimizer
from .pronunciation_engine import PronunciationEngine, get_pronunciation_engine
from .multilang_manager import MultiLanguageManager, Language, get_multilang_manager
from .timestamp_generator import TimestampGenerator, TimestampSequence, get_timestamp_generator
from .thinking_audio import ThinkingAudioGenerator, get_thinking_audio_generator
from .retry_engine import RetryEngine, CircuitBreaker, get_retry_engine
from .advanced_metrics import AdvancedMetricsEngine, get_advanced_metrics_engine
from .observability import ObservabilityEngine, get_observability_engine
from .security import SecurityEngine, get_security_engine
from .load_tester import LoadTester, LoadTestReport, get_load_tester

__version__ = "2.0-enterprise"

__all__ = [
    # Streaming
    "LowLatencyStreamEngine",
    "StreamPool",
    "get_stream_pool",
    
    # Interruption
    "InterruptionManager",
    "InterruptionRegistry",
    "get_interruption_registry",
    
    # SSML
    "SmartSSMLEngine",
    "get_ssml_engine",
    
    # Emotion
    "EmotionEngine",
    "EmotionType",
    "InterviewContext",
    "get_emotion_engine",
    
    # Persona
    "PersonaSelector",
    "PersonaType",
    "get_persona_selector",
    
    # Caching
    "PregeneratorManager",
    "get_pregenerator_manager",
    "MultiTierCache",
    "get_multi_tier_cache",
    
    # Audio
    "AudioOptimizer",
    "AudioCodec",
    "get_audio_optimizer",
    
    # Pronunciation
    "PronunciationEngine",
    "get_pronunciation_engine",
    
    # Language
    "MultiLanguageManager",
    "Language",
    "get_multilang_manager",
    
    # Timestamps
    "TimestampGenerator",
    "TimestampSequence",
    "get_timestamp_generator",
    
    # Thinking Audio
    "ThinkingAudioGenerator",
    "get_thinking_audio_generator",
    
    # Retry
    "RetryEngine",
    "CircuitBreaker",
    "get_retry_engine",
    
    # Metrics
    "AdvancedMetricsEngine",
    "get_advanced_metrics_engine",
    
    # Observability
    "ObservabilityEngine",
    "get_observability_engine",
    
    # Security
    "SecurityEngine",
    "get_security_engine",
    
    # Load Testing
    "LoadTester",
    "LoadTestReport",
    "get_load_tester",
]
