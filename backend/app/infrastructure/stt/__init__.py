"""
Speech-to-Text (STT) Infrastructure

Converts speech segments to text using Faster-Whisper.
Production-ready speech recognition layer.

Components:
  - FasterWhisperManager: Model management
  - SpeechRecognitionService: Main service
  - StreamingTranscriber: Concurrent processing
  - Normalizer: Text cleanup
  - Validator: Quality checks
  - Metrics: Performance tracking
"""

from .config import STTConfig, get_stt_config
from .models import Transcript, TranscriptMetadata, TranscriptionResult, TranscriptionError
from .whisper_manager import FasterWhisperManager, get_whisper_manager
from .speech_recognition import SpeechRecognitionService
from .streaming_transcriber import StreamingTranscriber, TranscriptionQueue
from .normalizer import TranscriptNormalizer
from .validator import TranscriptValidator, ValidationResult
from .metrics import STTMetrics, STTMetricsCollector, get_metrics_collector
from .performance import PerformanceMonitor, get_performance_monitor
from .events import (
    RecognitionStartedEvent,
    RecognitionCompletedEvent,
    RecognitionFailedEvent,
    TranscriptReadyEvent,
    STTEventBus,
)

__all__ = [
    # Configuration
    "STTConfig",
    "get_stt_config",
    # Models
    "Transcript",
    "TranscriptMetadata",
    "TranscriptionResult",
    "TranscriptionError",
    # Whisper Manager
    "FasterWhisperManager",
    "get_whisper_manager",
    # Services
    "SpeechRecognitionService",
    # Streaming
    "StreamingTranscriber",
    "TranscriptionQueue",
    # Normalization
    "TranscriptNormalizer",
    # Validation
    "TranscriptValidator",
    "ValidationResult",
    # Metrics
    "STTMetrics",
    "STTMetricsCollector",
    "get_metrics_collector",
    # Performance
    "PerformanceMonitor",
    "get_performance_monitor",
    # Events
    "RecognitionStartedEvent",
    "RecognitionCompletedEvent",
    "RecognitionFailedEvent",
    "TranscriptReadyEvent",
    "STTEventBus",
]
