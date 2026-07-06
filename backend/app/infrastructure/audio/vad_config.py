"""
Configuration - Part 6

Environment-based VAD configuration.
Supports customization without code changes.

Environment Variables:
  - VAD_SPEECH_THRESHOLD (default: 0.5)
  - VAD_SILENCE_THRESHOLD (default: 0.3)
  - VAD_MIN_SPEECH_DURATION_MS (default: 100)
  - VAD_MIN_SILENCE_DURATION_MS (default: 200)
  - VAD_MAX_SEGMENT_DURATION_MS (default: 30000)
  - VAD_SAMPLE_RATE (default: 16000)
  - VAD_FRAME_SIZE_MS (default: 32)
"""

import os
import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class VADSettings:
    """Complete VAD configuration from environment."""

    # Speech detection thresholds
    speech_threshold: float = 0.5
    silence_threshold: float = 0.3
    uncertain_threshold: float = 0.4

    # Speech detection frame counts
    min_speech_frames: int = 5  # ~160ms at 32ms per frame
    min_silence_frames: int = 10  # ~320ms at 32ms per frame

    # Segmentation
    min_speech_duration_ms: float = 100.0
    min_silence_duration_ms: float = 200.0
    max_segment_duration_ms: float = 30000.0  # 30 seconds

    # Audio parameters
    sample_rate: int = 16000
    frame_size_ms: int = 32
    channels: int = 1
    bit_depth: int = 16

    # Noise filtering
    spike_detection_threshold: float = 2.0
    max_click_duration_ms: float = 50.0

    # VAD model
    vad_model: str = "silero_vad"
    device: str = "cpu"
    use_onnx: bool = False

    @classmethod
    def from_env(cls) -> "VADSettings":
        """Load settings from environment variables."""
        return cls(
            speech_threshold=float(
                os.getenv("VAD_SPEECH_THRESHOLD", "0.5")
            ),
            silence_threshold=float(
                os.getenv("VAD_SILENCE_THRESHOLD", "0.3")
            ),
            uncertain_threshold=float(
                os.getenv("VAD_UNCERTAIN_THRESHOLD", "0.4")
            ),
            min_speech_frames=int(
                os.getenv("VAD_MIN_SPEECH_FRAMES", "5")
            ),
            min_silence_frames=int(
                os.getenv("VAD_MIN_SILENCE_FRAMES", "10")
            ),
            min_speech_duration_ms=float(
                os.getenv("VAD_MIN_SPEECH_DURATION_MS", "100.0")
            ),
            min_silence_duration_ms=float(
                os.getenv("VAD_MIN_SILENCE_DURATION_MS", "200.0")
            ),
            max_segment_duration_ms=float(
                os.getenv("VAD_MAX_SEGMENT_DURATION_MS", "30000.0")
            ),
            sample_rate=int(os.getenv("VAD_SAMPLE_RATE", "16000")),
            frame_size_ms=int(os.getenv("VAD_FRAME_SIZE_MS", "32")),
            channels=int(os.getenv("VAD_CHANNELS", "1")),
            bit_depth=int(os.getenv("VAD_BIT_DEPTH", "16")),
            spike_detection_threshold=float(
                os.getenv("VAD_SPIKE_DETECTION_THRESHOLD", "2.0")
            ),
            max_click_duration_ms=float(
                os.getenv("VAD_MAX_CLICK_DURATION_MS", "50.0")
            ),
            vad_model=os.getenv("VAD_MODEL", "silero_vad"),
            device=os.getenv("VAD_DEVICE", "cpu"),
            use_onnx=os.getenv("VAD_USE_ONNX", "false").lower() == "true",
        )

    def validate(self) -> bool:
        """Validate configuration."""
        errors = []

        if not (0.0 <= self.speech_threshold <= 1.0):
            errors.append(f"speech_threshold must be [0, 1], got {self.speech_threshold}")

        if not (0.0 <= self.silence_threshold <= 1.0):
            errors.append(f"silence_threshold must be [0, 1], got {self.silence_threshold}")

        if self.silence_threshold >= self.speech_threshold:
            errors.append(
                f"silence_threshold ({self.silence_threshold}) must be < "
                f"speech_threshold ({self.speech_threshold})"
            )

        if self.min_speech_duration_ms <= 0:
            errors.append(f"min_speech_duration_ms must be positive")

        if self.min_silence_duration_ms <= 0:
            errors.append(f"min_silence_duration_ms must be positive")

        if self.max_segment_duration_ms <= self.min_speech_duration_ms:
            errors.append(
                f"max_segment_duration_ms must be > min_speech_duration_ms"
            )

        if self.sample_rate not in [8000, 16000, 48000]:
            errors.append(f"sample_rate must be 8000, 16000, or 48000")

        if self.frame_size_ms <= 0:
            errors.append(f"frame_size_ms must be positive")

        if errors:
            for error in errors:
                logger.error(f"Configuration error: {error}")
            return False

        return True

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "speech_threshold": self.speech_threshold,
            "silence_threshold": self.silence_threshold,
            "uncertain_threshold": self.uncertain_threshold,
            "min_speech_frames": self.min_speech_frames,
            "min_silence_frames": self.min_silence_frames,
            "min_speech_duration_ms": self.min_speech_duration_ms,
            "min_silence_duration_ms": self.min_silence_duration_ms,
            "max_segment_duration_ms": self.max_segment_duration_ms,
            "sample_rate": self.sample_rate,
            "frame_size_ms": self.frame_size_ms,
            "channels": self.channels,
            "bit_depth": self.bit_depth,
            "spike_detection_threshold": self.spike_detection_threshold,
            "max_click_duration_ms": self.max_click_duration_ms,
            "vad_model": self.vad_model,
            "device": self.device,
        }


# Global settings instance
_vad_settings: Optional[VADSettings] = None


def get_vad_settings() -> VADSettings:
    """Get or create global VAD settings."""
    global _vad_settings
    if _vad_settings is None:
        _vad_settings = VADSettings.from_env()
        if not _vad_settings.validate():
            logger.warning("VAD configuration validation failed, using defaults")
            _vad_settings = VADSettings()
    return _vad_settings


def set_vad_settings(settings: VADSettings) -> None:
    """Set global VAD settings."""
    global _vad_settings
    _vad_settings = settings
    logger.info("VAD settings updated")


def reset_vad_settings() -> None:
    """Reset to environment-based settings."""
    global _vad_settings
    _vad_settings = None
