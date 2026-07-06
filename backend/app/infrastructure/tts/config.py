"""
TTS Configuration - Component 1

Environment-based configuration for Text-to-Speech layer.
Supports multiple providers with Edge TTS as default.

Configuration Variables:
  - VOICE_PROVIDER: TTS provider (edge, azure, elevenlabs, openai)
  - VOICE_NAME: Default voice identifier
  - SPEECH_RATE: Speaking rate modifier
  - SPEECH_PITCH: Pitch modifier
  - SPEECH_VOLUME: Volume level
  - OUTPUT_FORMAT: Audio format (mp3, wav, ogg)
  - STREAM_CHUNK_SIZE: Streaming chunk size in bytes
  - CACHE_ENABLED: Enable/disable caching
  - CACHE_SIZE: Cache size in MB
  - CACHE_TTL: Cache time-to-live in seconds
  - CONNECTION_TIMEOUT: Connection timeout in seconds
  - RETRY_COUNT: Number of retry attempts
"""

from __future__ import annotations

import os
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class TTSConfig(BaseModel):
    """Text-to-Speech configuration with validation."""

    # Provider Settings
    VOICE_PROVIDER: str = Field(
        default="edge",
        description="TTS provider (edge, azure, elevenlabs, openai)",
    )
    VOICE_NAME: str = Field(
        default="en-US-AriaNeural",
        description="Default voice identifier",
    )

    # Speech Parameters
    SPEECH_RATE: str = Field(
        default="+0%",
        description="Speaking rate modifier (-50% to +100%)",
    )
    SPEECH_PITCH: str = Field(
        default="+0Hz",
        description="Pitch modifier (-50Hz to +50Hz)",
    )
    SPEECH_VOLUME: str = Field(
        default="+0%",
        description="Volume level (-50% to +50%)",
    )

    # Output Settings
    OUTPUT_FORMAT: str = Field(
        default="mp3",
        description="Audio format (mp3, wav, ogg, opus)",
    )
    STREAM_CHUNK_SIZE: int = Field(
        default=4096,
        description="Streaming chunk size in bytes",
        ge=1024,
        le=65536,
    )

    # Cache Settings
    CACHE_ENABLED: bool = Field(
        default=True,
        description="Enable audio caching",
    )
    CACHE_SIZE: int = Field(
        default=100,
        description="Cache size in MB",
        ge=10,
        le=1000,
    )
    CACHE_TTL: int = Field(
        default=3600,
        description="Cache TTL in seconds",
        ge=60,
        le=86400,
    )

    # Connection Settings
    CONNECTION_TIMEOUT: int = Field(
        default=10,
        description="Connection timeout in seconds",
        ge=5,
        le=60,
    )
    RETRY_COUNT: int = Field(
        default=3,
        description="Number of retry attempts",
        ge=0,
        le=10,
    )

    # Performance Targets
    FIRST_AUDIO_TARGET_MS: int = Field(
        default=500,
        description="Target for first audio chunk",
    )
    CHUNK_LATENCY_TARGET_MS: int = Field(
        default=50,
        description="Target for chunk streaming latency",
    )

    @field_validator("VOICE_PROVIDER")
    @classmethod
    def validate_provider(cls, v: str) -> str:
        """Validate provider name."""
        allowed = ["edge", "azure", "elevenlabs", "openai"]
        if v.lower() not in allowed:
            raise ValueError(f"Provider must be one of: {allowed}")
        return v.lower()

    @field_validator("OUTPUT_FORMAT")
    @classmethod
    def validate_format(cls, v: str) -> str:
        """Validate audio format."""
        allowed = ["mp3", "wav", "ogg", "opus"]
        if v.lower() not in allowed:
            raise ValueError(f"Format must be one of: {allowed}")
        return v.lower()

    @field_validator("SPEECH_RATE")
    @classmethod
    def validate_rate(cls, v: str) -> str:
        """Validate speech rate format."""
        if not v.endswith("%"):
            raise ValueError("Speech rate must end with '%'")
        try:
            rate = int(v[:-1])
            if not (-50 <= rate <= 100):
                raise ValueError("Speech rate must be between -50% and +100%")
        except ValueError as e:
            raise ValueError(f"Invalid speech rate: {e}")
        return v

    @field_validator("SPEECH_PITCH")
    @classmethod
    def validate_pitch(cls, v: str) -> str:
        """Validate pitch format."""
        if not v.endswith("Hz"):
            raise ValueError("Speech pitch must end with 'Hz'")
        try:
            pitch = int(v[:-2])
            if not (-50 <= pitch <= 50):
                raise ValueError("Speech pitch must be between -50Hz and +50Hz")
        except ValueError as e:
            raise ValueError(f"Invalid pitch: {e}")
        return v

    @classmethod
    def from_env(cls) -> TTSConfig:
        """Load configuration from environment variables."""
        return cls(
            VOICE_PROVIDER=os.getenv("VOICE_PROVIDER", "edge"),
            VOICE_NAME=os.getenv("VOICE_NAME", "en-US-AriaNeural"),
            SPEECH_RATE=os.getenv("SPEECH_RATE", "+0%"),
            SPEECH_PITCH=os.getenv("SPEECH_PITCH", "+0Hz"),
            SPEECH_VOLUME=os.getenv("SPEECH_VOLUME", "+0%"),
            OUTPUT_FORMAT=os.getenv("OUTPUT_FORMAT", "mp3"),
            STREAM_CHUNK_SIZE=int(os.getenv("STREAM_CHUNK_SIZE", "4096")),
            CACHE_ENABLED=os.getenv("CACHE_ENABLED", "true").lower() == "true",
            CACHE_SIZE=int(os.getenv("CACHE_SIZE", "100")),
            CACHE_TTL=int(os.getenv("CACHE_TTL", "3600")),
            CONNECTION_TIMEOUT=int(os.getenv("CONNECTION_TIMEOUT", "10")),
            RETRY_COUNT=int(os.getenv("RETRY_COUNT", "3")),
            FIRST_AUDIO_TARGET_MS=int(os.getenv("FIRST_AUDIO_TARGET_MS", "500")),
            CHUNK_LATENCY_TARGET_MS=int(os.getenv("CHUNK_LATENCY_TARGET_MS", "50")),
        )

    def to_dict(self) -> dict:
        """Export configuration as dictionary."""
        return self.model_dump()

    def validate_config(self) -> tuple[bool, list[str]]:
        """
        Validate complete configuration.
        
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []

        # Validate chunk size
        if self.STREAM_CHUNK_SIZE % 1024 != 0:
            errors.append("STREAM_CHUNK_SIZE should be a multiple of 1024")

        # Validate cache settings
        if self.CACHE_ENABLED and self.CACHE_SIZE < 10:
            errors.append("CACHE_SIZE too small, minimum 10MB recommended")

        # Validate timeout
        if self.CONNECTION_TIMEOUT < 5:
            errors.append("CONNECTION_TIMEOUT too low, minimum 5 seconds recommended")

        return len(errors) == 0, errors


# Global configuration singleton
_config: Optional[TTSConfig] = None


def get_tts_config() -> TTSConfig:
    """Get global TTS configuration singleton."""
    global _config
    if _config is None:
        _config = TTSConfig.from_env()
    return _config


def reset_config() -> None:
    """Reset configuration (useful for testing)."""
    global _config
    _config = None
