"""
Faster-Whisper Manager - Component 2

Singleton model management for Faster-Whisper.
Handles lazy initialization, caching, and thread-safety.

Features:
  - Singleton pattern
  - Lazy loading
  - Model caching
  - Thread-safe
  - Warm-up inference
  - CPU/GPU support
"""

import asyncio
import logging
import time
from typing import Optional, Dict, Any
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)


class FasterWhisperManager:
    """
    Manages Faster-Whisper model lifecycle.
    Thread-safe singleton for model inference.
    """

    _instance: Optional["FasterWhisperManager"] = None
    _lock = asyncio.Lock()

    def __new__(cls) -> "FasterWhisperManager":
        """Singleton pattern implementation."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize manager."""
        if hasattr(self, "_initialized"):
            return

        self._model: Optional[Any] = None
        self._config: Optional[Any] = None
        self._executor: Optional[ThreadPoolExecutor] = None
        self._initialized = False
        self._loading = False

        logger.info("FasterWhisperManager initialized")

    async def initialize(self, config: Any) -> None:
        """
        Initialize the manager with configuration.

        Args:
            config: STTConfig instance
        """
        async with self._lock:
            if self._initialized:
                logger.debug("Manager already initialized, skipping")
                return

            if self._loading:
                logger.debug("Model loading in progress, waiting...")
                while self._loading:
                    await asyncio.sleep(0.1)
                return

            self._loading = True
            self._config = config

            try:
                await self._load_model()
                self._executor = ThreadPoolExecutor(
                    max_workers=1,  # Single model instance
                    thread_name_prefix="whisper",
                )
                
                # Warm-up inference
                await self._warmup()
                
                self._initialized = True
                logger.info(
                    f"Manager initialized (model: {config.model}, "
                    f"device: {config.device})"
                )

            except Exception as e:
                logger.error(f"Failed to initialize manager: {e}")
                self._loading = False
                raise
            finally:
                self._loading = False

    async def _load_model(self) -> None:
        """Load Faster-Whisper model."""
        try:
            logger.info(f"Loading Faster-Whisper model: {self._config.model}")

            # Import here to avoid hard dependency
            from faster_whisper import WhisperModel

            self._model = WhisperModel(
                model_size_or_path=self._config.model,
                device=self._config.device,
                compute_type=self._config.compute_type,
                cpu_threads=self._config.cpu_threads,
                num_workers=1,
            )

            logger.info(f"Faster-Whisper model loaded: {self._config.model}")

        except ImportError:
            raise RuntimeError(
                "faster-whisper not installed. "
                "Install with: pip install faster-whisper"
            )

    async def _warmup(self) -> None:
        """Warm up model with test inference."""
        try:
            logger.info("Warming up Faster-Whisper model...")

            # Create short silence audio
            import numpy as np

            silence = np.zeros(16000, dtype=np.float32)  # 1 second of silence

            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                self._executor,
                self._model.transcribe,
                silence,
            )

            logger.info("Model warm-up completed")

        except Exception as e:
            logger.warning(f"Model warm-up failed (non-fatal): {e}")

    async def transcribe(
        self,
        audio: Any,
        language: Optional[str] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        Transcribe audio.

        Args:
            audio: Audio data (numpy array or file path)
            language: Language code (e.g., 'en', 'te', 'hi')
            **kwargs: Additional arguments for transcribe

        Returns:
            Transcription result dictionary
        """
        if not self._initialized:
            raise RuntimeError("Manager not initialized")

        if self._model is None:
            raise RuntimeError("Model not loaded")

        start_time = time.time()

        try:
            loop = asyncio.get_event_loop()

            segments, info = await loop.run_in_executor(
                self._executor,
                lambda: self._model.transcribe(
                    audio,
                    language=language or self._config.language,
                    beam_size=self._config.beam_size,
                    temperature=self._config.temperature,
                    **kwargs,
                ),
            )

            latency_ms = (time.time() - start_time) * 1000

            # Collect results
            text_parts = []
            for segment in segments:
                text_parts.append(segment.text)

            full_text = " ".join(text_parts).strip()

            return {
                "text": full_text,
                "language": info.language,
                "language_probability": getattr(info, "language_probability", 0.0),
                "segments": [
                    {
                        "text": seg.text,
                        "start": seg.start,
                        "end": seg.end,
                    }
                    for seg in segments
                ],
                "latency_ms": latency_ms,
            }

        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            raise

    async def get_model_info(self) -> dict:
        """Get model information."""
        if not self._initialized:
            return {"status": "not_initialized"}

        return {
            "model": self._config.model if self._config else None,
            "device": self._config.device if self._config else None,
            "compute_type": self._config.compute_type if self._config else None,
            "initialized": self._initialized,
        }

    async def shutdown(self) -> None:
        """Shutdown manager and cleanup resources."""
        async with self._lock:
            if self._executor:
                self._executor.shutdown(wait=True)
                self._executor = None

            self._model = None
            self._initialized = False
            logger.info("FasterWhisperManager shutdown complete")


# Global manager instance
_manager: Optional[FasterWhisperManager] = None


async def get_whisper_manager() -> FasterWhisperManager:
    """Get global Faster-Whisper manager."""
    global _manager
    if _manager is None:
        _manager = FasterWhisperManager()
    return _manager


async def initialize_whisper_manager(config: Any) -> None:
    """Initialize global Faster-Whisper manager."""
    manager = await get_whisper_manager()
    await manager.initialize(config)
