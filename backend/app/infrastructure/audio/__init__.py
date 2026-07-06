"""
Audio Transport Layer
Handles real-time voice transport between client and backend.
No speech recognition, LLM, or TTS—transport only.

Components:
  - Protocol: Binary frame format with versioning
  - Buffers: Async circular buffers for incoming/outgoing audio
  - StreamController: State machine for stream lifecycle
  - Session: Metadata and statistics tracking
  - Codec: Abstraction for audio codec support
  - VAD: Interface for voice activity detection
  - Pipeline: Orchestrates frame processing through components
"""

from .protocol import (
    AudioMessageType,
    AudioCodec,
    AudioFrameHeader,
    AudioFrame,
    PROTOCOL_VERSION,
)

from .buffers import (
    AsyncCircularBuffer,
    BufferMetrics,
    BufferOverflowStrategy,
    AudioBufferPool,
)

from .stream_controller import (
    AudioStreamController,
    StreamState,
    StreamEvent,
)

from .session import (
    AudioSession,
    LatencyStats,
    PacketLossStats,
    JitterStats,
)

from .codec import (
    ICodec,
    PCM16Codec,
    PCM32Codec,
    CodecRegistry,
    get_codec_registry,
)

from .vad import (
    IVADService,
    VADServiceStub,
    ActivityState,
    VADResult,
)

from .pipeline import (
    AudioPipeline,
    PipelineConfig,
)

from .events import (
    AudioEventType,
    AudioStartedEvent,
    AudioChunkReceivedEvent,
    AudioPausedEvent,
    AudioResumedEvent,
    AudioEndedEvent,
    AudioCancelledEvent,
    AudioOverflowEvent,
    AudioTimeoutEvent,
    AudioErrorEvent,
    AudioActivityDetectedEvent,
    AudioEventBus,
)

from .flow_control import (
    FlowController,
    SequenceWindow,
    CongestionDetector,
)

from .performance import (
    FrameProcessingMetrics,
    StreamPool,
    ProcessingPipeline,
    PerformanceBudget,
    PerformanceMonitor,
)

from .monitoring import (
    AudioMetricsCollector,
    MetricPoint,
    MetricSeries,
)

# VAD Components (Phase 8)
from .vad_silero import SileroVAD, SileroVADConfig
from .vad_detector import SpeechDetector, SpeechState, SpeechTransition
from .vad_segmenter import VoiceSegmenter, SegmentationConfig, SpeechSegment
from .vad_noise_filter import NoiseFilter, NoiseFilterConfig
from .vad_service import IntegratedVADService
from .vad_config import VADSettings, get_vad_settings, set_vad_settings
from .vad_performance import VADPerformanceMonitor, VADStreamPool, get_performance_monitor, get_stream_pool
from .vad_monitoring import VADMetrics, VADMetricsCollector, get_metrics_collector

__all__ = [
    # Protocol
    "AudioMessageType",
    "AudioCodec",
    "AudioFrameHeader",
    "AudioFrame",
    "PROTOCOL_VERSION",
    # Buffers
    "AsyncCircularBuffer",
    "BufferMetrics",
    "BufferOverflowStrategy",
    "AudioBufferPool",
    # Stream Controller
    "AudioStreamController",
    "StreamState",
    "StreamEvent",
    # Session
    "AudioSession",
    "LatencyStats",
    "PacketLossStats",
    "JitterStats",
    # Codec
    "ICodec",
    "PCM16Codec",
    "PCM32Codec",
    "CodecRegistry",
    "get_codec_registry",
    # VAD
    "IVADService",
    "VADServiceStub",
    "ActivityState",
    "VADResult",
    # Pipeline
    "AudioPipeline",
    "PipelineConfig",
    # Events
    "AudioEventType",
    "AudioStartedEvent",
    "AudioChunkReceivedEvent",
    "AudioPausedEvent",
    "AudioResumedEvent",
    "AudioEndedEvent",
    "AudioCancelledEvent",
    "AudioOverflowEvent",
    "AudioTimeoutEvent",
    "AudioErrorEvent",
    "AudioActivityDetectedEvent",
    "AudioEventBus",
    # Flow Control
    "FlowController",
    "SequenceWindow",
    "CongestionDetector",
    # Performance
    "FrameProcessingMetrics",
    "StreamPool",
    "ProcessingPipeline",
    "PerformanceBudget",
    "PerformanceMonitor",
    # Monitoring
    "AudioMetricsCollector",
    "MetricPoint",
    "MetricSeries",
    # VAD Components
    "SileroVAD",
    "SileroVADConfig",
    "SpeechDetector",
    "SpeechState",
    "SpeechTransition",
    "VoiceSegmenter",
    "SegmentationConfig",
    "SpeechSegment",
    "NoiseFilter",
    "NoiseFilterConfig",
    "IntegratedVADService",
    "VADSettings",
    "get_vad_settings",
    "set_vad_settings",
    "VADPerformanceMonitor",
    "VADStreamPool",
    "get_performance_monitor",
    "get_stream_pool",
    "VADMetrics",
    "VADMetricsCollector",
    "get_metrics_collector",
]
