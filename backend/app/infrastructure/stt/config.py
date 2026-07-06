"""
STT Configuration - Component 11

Environment-based configuration for Speech-to-Text.
Supports Faster-Whisper model selection and optimization.

Environment Variables:
  - WHISPER_MODEL (default: tiny)
  - WHISPER_DEVICE (default: cpu)
  - WHISPER_COMPUTE_TYPE (default: int8)
  - WHISPER_CPU_THREADS (default: 4)
  - WHISPER_BEAM_SIZE (default: 5)
  - WHISPER_LANGUAGE (default: auto)
  - WHISPER_TEMPERATURE (default: 0.0)
  - WHISPER_CONFIDENCE_THRESHOLD (default: 0.5)
  - WHISPER_WORKER_THREADS (default: 4)
"""

import os
import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class STTConfig:
    """STT Configuration."""

    # Model selection
    model: str = "tiny"  # tiny, base, small, medium, large-v3
    device: str = "cpu"  # cpu, cuda, mps
    compute_type: str = "int8"  # int8, int16, float16, float32

    # Performance
    cpu_threads: int = 4
    beam_size: int = 5
    temperature: float = 0.0

    # Language
    language: str = "auto"  # auto, en, te, hi, etc.

    # Quality thresholds
    confidence_threshold: float = 0.5  # 0.0-1.0

    # Concurrency
    worker_threads: int = 4
    queue_size: int = 1000
    max_retries: int = 3
    timeout_seconds: float = 30.0

    @classmethod
    def from_env(cls) -> "STTConfig":
        """Load configuration from environment variables."""
        return cls(
            model=os.getenv("WHISPER_MODEL", "tiny"),
            device=os.getenv("WHISPER_DEVICE", "cpu"),
            compute_type=os.getenv("WHISPER_COMPUTE_TYPE", "int8"),
            cpu_threads=int(os.getenv("WHISPER_CPU_THREADS", "4")),
            beam_size=int(os.getenv("WHISPER_BEAM_SIZE", "5")),
            temperature=float(os.getenv("WHISPER_TEMPERATURE", "0.0")),
            language=os.getenv("WHISPER_LANGUAGE", "auto"),
            confidence_threshold=float(os.getenv("WHISPER_CONFIDENCE_THRESHOLD", "0.5")),
            worker_threads=int(os.getenv("WHISPER_WORKER_THREADS", "4")),
            queue_size=int(os.getenv("WHISPER_QUEUE_SIZE", "1000")),
            max_retries=int(os.getenv("WHISPER_MAX_RETRIES", "3")),
            timeout_seconds=float(os.getenv("WHISPER_TIMEOUT_SECONDS", "30.0")),
        )

    def validate(self) -> bool:
        """Validate configuration."""
        errors = []

        # Model validation
        valid_models = ["tiny", "base", "small", "medium", "large-v3"]
        if self.model not in valid_models:
            errors.append(f"model must be one of {valid_models}, got {self.model}")

        # Device validation
        valid_devices = ["cpu", "cuda", "mps"]
        if self.device not in valid_devices:
            errors.append(f"device must be one of {valid_devices}, got {self.device}")

        # Compute type validation
        valid_compute = ["int8", "int16", "float16", "float32"]
        if self.compute_type not in valid_compute:
            errors.append(f"compute_type must be one of {valid_compute}, got {self.compute_type}")

        # Threshold validation
        if not (0.0 <= self.confidence_threshold <= 1.0):
            errors.append(f"confidence_threshold must be [0.0, 1.0], got {self.confidence_threshold}")

        # Temperature validation
        if not (0.0 <= self.temperature <= 1.0):
            errors.append(f"temperature must be [0.0, 1.0], got {self.temperature}")

        # Thread validation
        if self.cpu_threads < 1:
            errors.append(f"cpu_threads must be >= 1, got {self.cpu_threads}")

        if self.worker_threads < 1:
            errors.append(f"worker_threads must be >= 1, got {self.worker_threads}")

        if errors:
            for error in errors:
                logger.error(f"Configuration error: {error}")
            return False

        logger.info(
            f"STT Config validated: model={self.model}, device={self.device}, "
            f"compute_type={self.compute_type}"
        )
        return True

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "model": self.model,
            "device": self.device,
            "compute_type": self.compute_type,
            "cpu_threads": self.cpu_threads,
            "beam_size": self.beam_size,
            "temperature": self.temperature,
            "language": self.language,
            "confidence_threshold": self.confidence_threshold,
            "worker_threads": self.worker_threads,
            "queue_size": self.queue_size,
        }


# Global configuration
_stt_config: Optional[STTConfig] = None


def get_stt_config() -> STTConfig:
    """Get or create global STT configuration."""
    global _stt_config
    if _stt_config is None:
        _stt_config = STTConfig.from_env()
        if not _stt_config.validate():
            logger.warning("STT configuration validation failed, using defaults")
            _stt_config = STTConfig()
    return _stt_config


def set_stt_config(config: STTConfig) -> None:
    """Set global STT configuration."""
    global _stt_config
    _stt_config = config
    logger.info("STT configuration updated")


def reset_stt_config() -> None:
    """Reset to environment-based configuration."""
    global _stt_config
    _stt_config = None
