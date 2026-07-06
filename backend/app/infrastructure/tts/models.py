"""
TTS Models - Component 2

Strongly-typed models for Text-to-Speech layer.
All models use dataclasses or Pydantic for validation.

Models:
  - SpeechRequest: Request to synthesize speech
  - SpeechResponse: Response containing audio
  - VoiceProfile: Voice characteristics
  - AudioChunk: Single audio chunk
  - AudioMetadata: Audio metadata
  - TTSMetrics: Performance metrics
  - TTSHealth: Health status
  - TTSError: Error information

Enums:
  - VoiceProvider: TTS provider type
  - AudioFormat: Audio format type
  - VoiceGender: Voice gender
  - VoiceStyle: Voice style/emotion
  - SpeechState: Speech generation state
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ═══════════════════════════════════════════════════════════════
# ENUMS
# ═══════════════════════════════════════════════════════════════


class VoiceProvider(str, Enum):
    """TTS provider options."""

    EDGE = "edge"
    AZURE = "azure"
    ELEVENLABS = "elevenlabs"
    OPENAI = "openai"


class AudioFormat(str, Enum):
    """Audio format options."""

    MP3 = "mp3"
    WAV = "wav"
    OGG = "ogg"
    OPUS = "opus"
    PCM = "pcm"


class VoiceGender(str, Enum):
    """Voice gender classification."""

    MALE = "male"
    FEMALE = "female"
    NEUTRAL = "neutral"


class VoiceStyle(str, Enum):
    """Voice style/emotion."""

    NEUTRAL = "neutral"
    CHEERFUL = "cheerful"
    EMPATHETIC = "empathetic"
    FRIENDLY = "friendly"
    PROFESSIONAL = "professional"
    SERIOUS = "serious"
    CALM = "calm"
    EXCITED = "excited"


class SpeechState(str, Enum):
    """Speech generation state."""

    PENDING = "pending"
    GENERATING = "generating"
    STREAMING = "streaming"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


# ═══════════════════════════════════════════════════════════════
# REQUEST/RESPONSE MODELS
# ═══════════════════════════════════════════════════════════════


class SpeechRequest(BaseModel):
    """Request to synthesize speech."""

    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str = Field(..., description="Interview session ID")
    text: str = Field(..., description="Text to synthesize", min_length=1)
    voice_name: Optional[str] = Field(None, description="Override default voice")
    rate: Optional[str] = Field(None, description="Override speech rate")
    pitch: Optional[str] = Field(None, description="Override pitch")
    volume: Optional[str] = Field(None, description="Override volume")
    style: Optional[VoiceStyle] = Field(None, description="Voice style")
    use_ssml: bool = Field(default=False, description="Use SSML tags")
    cache_enabled: bool = Field(default=True, description="Enable caching")
    stream: bool = Field(default=True, description="Stream audio chunks")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "session-123",
                "text": "What is your experience with Python?",
                "voice_name": "en-US-AriaNeural",
                "stream": True,
            }
        }


class SpeechResponse(BaseModel):
    """Response containing synthesized audio."""

    response_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    request_id: str
    session_id: str
    audio_data: Optional[bytes] = Field(None, description="Complete audio (non-streaming)")
    audio_url: Optional[str] = Field(None, description="Audio URL if cached")
    metadata: AudioMetadata
    state: SpeechState = Field(default=SpeechState.COMPLETED)
    error: Optional[str] = Field(None, description="Error message if failed")
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ═══════════════════════════════════════════════════════════════
# VOICE MODELS
# ═══════════════════════════════════════════════════════════════


@dataclass
class VoiceProfile:
    """Voice profile with characteristics."""

    voice_id: str
    name: str
    display_name: str
    locale: str
    gender: VoiceGender
    provider: VoiceProvider
    
    # Voice characteristics
    supported_styles: list[VoiceStyle] = field(default_factory=lambda: [VoiceStyle.NEUTRAL])
    sample_rate: int = 24000
    sample_text: str = "Hello, I'm an AI interviewer. How are you today?"
    
    # Metadata
    is_premium: bool = False
    is_neural: bool = True
    description: str = ""

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "voice_id": self.voice_id,
            "name": self.name,
            "display_name": self.display_name,
            "locale": self.locale,
            "gender": self.gender.value,
            "provider": self.provider.value,
            "supported_styles": [s.value for s in self.supported_styles],
            "sample_rate": self.sample_rate,
            "is_premium": self.is_premium,
            "is_neural": self.is_neural,
        }


# ═══════════════════════════════════════════════════════════════
# AUDIO MODELS
# ═══════════════════════════════════════════════════════════════


@dataclass
class AudioChunk:
    """Single audio chunk for streaming."""

    chunk_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    sequence: int = 0
    data: bytes = b""
    size_bytes: int = 0
    is_final: bool = False
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> dict:
        """Convert to dictionary (excluding binary data)."""
        return {
            "chunk_id": self.chunk_id,
            "sequence": self.sequence,
            "size_bytes": self.size_bytes,
            "is_final": self.is_final,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class AudioMetadata:
    """Audio metadata."""

    format: AudioFormat
    duration_seconds: float = 0.0
    size_bytes: int = 0
    sample_rate: int = 24000
    bit_rate: int = 48000
    channels: int = 1
    text_length: int = 0
    voice_name: str = ""
    cached: bool = False
    generation_time_ms: float = 0.0
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "format": self.format.value,
            "duration_seconds": self.duration_seconds,
            "size_bytes": self.size_bytes,
            "sample_rate": self.sample_rate,
            "bit_rate": self.bit_rate,
            "channels": self.channels,
            "text_length": self.text_length,
            "voice_name": self.voice_name,
            "cached": self.cached,
            "generation_time_ms": self.generation_time_ms,
        }


# ═══════════════════════════════════════════════════════════════
# METRICS MODELS
# ═══════════════════════════════════════════════════════════════


@dataclass
class TTSMetrics:
    """TTS performance metrics."""

    session_id: str

    # Generation metrics
    requests_total: int = 0
    requests_successful: int = 0
    requests_failed: int = 0
    requests_cached: int = 0

    # Latency metrics (ms)
    first_audio_latency_ms: list[float] = field(default_factory=list)
    chunk_latency_ms: list[float] = field(default_factory=list)
    total_generation_time_ms: list[float] = field(default_factory=list)

    # Audio metrics
    characters_synthesized: int = 0
    audio_duration_seconds: float = 0.0
    audio_size_bytes: int = 0

    # Cache metrics
    cache_hits: int = 0
    cache_misses: int = 0

    # Computed metrics
    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        if self.requests_total == 0:
            return 0.0
        return (self.requests_successful / self.requests_total) * 100

    @property
    def cache_hit_rate(self) -> float:
        """Calculate cache hit rate."""
        total = self.cache_hits + self.cache_misses
        if total == 0:
            return 0.0
        return (self.cache_hits / total) * 100

    @property
    def avg_first_audio_ms(self) -> float:
        """Average first audio latency."""
        if not self.first_audio_latency_ms:
            return 0.0
        return sum(self.first_audio_latency_ms) / len(self.first_audio_latency_ms)

    @property
    def avg_chunk_latency_ms(self) -> float:
        """Average chunk latency."""
        if not self.chunk_latency_ms:
            return 0.0
        return sum(self.chunk_latency_ms) / len(self.chunk_latency_ms)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "session_id": self.session_id,
            "requests": {
                "total": self.requests_total,
                "successful": self.requests_successful,
                "failed": self.requests_failed,
                "cached": self.requests_cached,
            },
            "latency": {
                "avg_first_audio_ms": round(self.avg_first_audio_ms, 2),
                "avg_chunk_ms": round(self.avg_chunk_latency_ms, 2),
            },
            "audio": {
                "characters": self.characters_synthesized,
                "duration_seconds": round(self.audio_duration_seconds, 2),
                "size_mb": round(self.audio_size_bytes / 1024 / 1024, 2),
            },
            "cache": {
                "hits": self.cache_hits,
                "misses": self.cache_misses,
                "hit_rate": round(self.cache_hit_rate, 1),
            },
            "success_rate": round(self.success_rate, 1),
        }


# ═══════════════════════════════════════════════════════════════
# HEALTH MODELS
# ═══════════════════════════════════════════════════════════════


@dataclass
class TTSHealth:
    """TTS health status."""

    status: str  # healthy, degraded, unhealthy
    provider_available: bool = True
    cache_operational: bool = True
    avg_latency_ms: float = 0.0
    active_syntheses: int = 0
    queue_size: int = 0
    error_rate: float = 0.0
    last_check: datetime = field(default_factory=datetime.utcnow)
    issues: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "status": self.status,
            "provider_available": self.provider_available,
            "cache_operational": self.cache_operational,
            "avg_latency_ms": round(self.avg_latency_ms, 2),
            "active_syntheses": self.active_syntheses,
            "queue_size": self.queue_size,
            "error_rate": round(self.error_rate, 2),
            "last_check": self.last_check.isoformat(),
            "issues": self.issues,
        }


# ═══════════════════════════════════════════════════════════════
# ERROR MODELS
# ═══════════════════════════════════════════════════════════════


@dataclass
class TTSError:
    """TTS error information."""

    error_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    error_type: str = ""
    error_message: str = ""
    session_id: Optional[str] = None
    request_id: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.utcnow)
    retryable: bool = False
    retry_count: int = 0

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "error_id": self.error_id,
            "error_type": self.error_type,
            "error_message": self.error_message,
            "session_id": self.session_id,
            "request_id": self.request_id,
            "timestamp": self.timestamp.isoformat(),
            "retryable": self.retryable,
            "retry_count": self.retry_count,
        }
