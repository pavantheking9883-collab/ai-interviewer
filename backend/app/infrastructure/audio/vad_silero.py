"""
Silero VAD Integration - Part 1

Implements IVADService with Silero VAD backend.
Provides speech detection with configurable thresholds.

Features:
  - CPU inference (no GPU needed)
  - Configurable speech/silence thresholds
  - Async processing (non-blocking)
  - Streaming mode (stateful detection)
  - Confidence scoring
"""

import asyncio
import logging
import torch
import numpy as np
from typing import Optional, List, Tuple
from dataclasses import dataclass
import time

from .vad import IVADService, ActivityState, VADResult

logger = logging.getLogger(__name__)


@dataclass
class SileroVADConfig:
    """Configuration for Silero VAD."""

    model_name: str = "silero_vad"
    repo_or_dir: str = "snakers4/silero-vad"
    device: str = "cpu"  # Always CPU for inference
    threshold_speech: float = 0.5  # Speech confidence threshold
    threshold_silence: float = 0.3  # Silence threshold (below this is silence)
    threshold_uncertain: float = 0.4  # Uncertain region
    sample_rate: int = 16000  # Default sample rate
    frame_size_ms: int = 32  # Frame size in milliseconds
    max_speakers: int = 1  # Single speaker
    use_onnx: bool = False  # Use ONNX runtime (faster, smaller)


class SileroVAD(IVADService):
    """
    Silero VAD implementation.
    
    Detects voice activity using Silero VAD model.
    Provides streaming inference with state tracking.
    """

    def __init__(self, config: Optional[SileroVADConfig] = None):
        """Initialize Silero VAD."""
        self.config = config or SileroVADConfig()
        self._running = False
        self._model: Optional[torch.jit.ScriptModule] = None
        self._sample_rate = self.config.sample_rate
        self._channels = 1
        self._frame_size = 0

        # State tracking
        self._last_confidence: float = 0.0
        self._consecutive_speech_frames = 0
        self._consecutive_silence_frames = 0

        # Statistics
        self._frames_processed = 0
        self._speech_frames = 0
        self._silence_frames = 0
        self._total_latency = 0.0

        # Lock for thread safety
        self._lock = asyncio.Lock()

        logger.info(
            f"SileroVAD initialized (device: {self.config.device}, "
            f"speech_threshold: {self.config.threshold_speech})"
        )

    async def start(self, sample_rate: int, channels: int) -> None:
        """
        Initialize VAD for a stream.

        Args:
            sample_rate: Audio sample rate in Hz
            channels: Number of audio channels (must be 1)

        Raises:
            ValueError: If parameters not supported
        """
        async with self._lock:
            if channels != 1:
                raise ValueError("Silero VAD only supports mono audio (channels=1)")

            if sample_rate not in [8000, 16000, 48000]:
                raise ValueError(
                    f"Silero VAD only supports 8kHz, 16kHz, 48kHz. Got {sample_rate}"
                )

            self._sample_rate = sample_rate
            self._channels = channels

            # Calculate frame size in samples
            self._frame_size = int(
                (self._sample_rate * self.config.frame_size_ms) / 1000
            )

            # Load model if not already loaded
            if self._model is None:
                await self._load_model()

            # Reset state
            self._consecutive_speech_frames = 0
            self._consecutive_silence_frames = 0
            self._last_confidence = 0.0
            self._frames_processed = 0
            self._speech_frames = 0
            self._silence_frames = 0
            self._total_latency = 0.0

            self._running = True
            logger.info(
                f"SileroVAD started (sample_rate: {sample_rate}, "
                f"frame_size: {self._frame_size} samples)"
            )

    async def _load_model(self) -> None:
        """Load Silero VAD model."""
        try:
            logger.info("Loading Silero VAD model...")

            # Try to load using torch.jit.load from torch hub
            # This downloads the model automatically if not cached
            if not self.config.use_onnx:
                self._model = torch.jit.load(
                    f"https://models.silero.ai/vad_models/{self.config.model_name}.jit",
                    map_location=self.config.device,
                )
                logger.info("Silero VAD model loaded successfully")
            else:
                # ONNX version (requires onnxruntime)
                # For now, use PyTorch version
                import warnings

                warnings.warn("ONNX runtime not configured, using PyTorch")
                self._model = torch.jit.load(
                    f"https://models.silero.ai/vad_models/{self.config.model_name}.jit",
                    map_location=self.config.device,
                )

        except Exception as e:
            logger.error(f"Failed to load Silero VAD model: {e}")
            raise RuntimeError(f"Failed to load Silero VAD model: {e}")

    async def stop(self) -> None:
        """Stop VAD processing and cleanup resources."""
        async with self._lock:
            self._running = False
            # Model stays loaded (reusable across streams)
            logger.info("SileroVAD stopped")

    async def process_chunk(self, audio_chunk: bytes) -> VADResult:
        """
        Process an audio chunk for voice activity.

        Args:
            audio_chunk: Raw audio data (PCM 16-bit, little-endian)

        Returns:
            VADResult with activity state and confidence

        Raises:
            RuntimeError: If VAD not started
        """
        if not self._running:
            raise RuntimeError("VAD not started")

        if self._model is None:
            raise RuntimeError("Model not loaded")

        start_time = time.time()

        async with self._lock:
            # Convert bytes to numpy array (PCM 16-bit)
            audio_np = np.frombuffer(audio_chunk, dtype=np.int16)

            # Normalize to [-1, 1] range
            audio_float = audio_np.astype(np.float32) / 32768.0

            # Ensure correct frame size
            if len(audio_float) < self._frame_size:
                # Pad with zeros if needed
                audio_float = np.pad(
                    audio_float,
                    (0, self._frame_size - len(audio_float)),
                    mode="constant",
                )
            elif len(audio_float) > self._frame_size:
                # Truncate if too long
                audio_float = audio_float[: self._frame_size]

            # Convert to torch tensor
            audio_tensor = torch.from_numpy(audio_float).unsqueeze(0)

            # Run inference
            try:
                # Silero VAD returns confidence score [0, 1]
                with torch.no_grad():
                    confidence = self._model(audio_tensor, self._sample_rate).item()
            except Exception as e:
                logger.error(f"VAD inference error: {e}")
                confidence = 0.0

            # Track state
            self._consecutive_speech_frames = (
                self._consecutive_speech_frames + 1
                if confidence > self.config.threshold_speech
                else 0
            )
            self._consecutive_silence_frames = (
                self._consecutive_silence_frames + 1
                if confidence < self.config.threshold_silence
                else 0
            )

            self._last_confidence = confidence
            self._frames_processed += 1

            if confidence > self.config.threshold_speech:
                self._speech_frames += 1
            elif confidence < self.config.threshold_silence:
                self._silence_frames += 1

            # Determine activity state
            if confidence > self.config.threshold_speech:
                state = ActivityState.SPEECH
            elif confidence < self.config.threshold_silence:
                state = ActivityState.SILENCE
            else:
                state = ActivityState.UNCERTAIN

            # Calculate latency
            latency_ms = (time.time() - start_time) * 1000
            self._total_latency += latency_ms

            # Create result
            result = VADResult(
                state=state,
                confidence=confidence,
                start_sample=0,
                end_sample=len(audio_float),
                is_final=False,
            )

            return result

    async def reset(self) -> None:
        """Reset VAD state (e.g., for pause/resume)."""
        async with self._lock:
            self._consecutive_speech_frames = 0
            self._consecutive_silence_frames = 0
            self._last_confidence = 0.0
            logger.info("SileroVAD state reset")

    async def is_running(self) -> bool:
        """Check if VAD service is running."""
        async with self._lock:
            return self._running

    async def get_latency_ms(self) -> float:
        """Get average processing latency in milliseconds."""
        if self._frames_processed == 0:
            return 0.0
        return self._total_latency / self._frames_processed

    async def get_confidence(self) -> float:
        """Get last confidence score."""
        async with self._lock:
            return self._last_confidence

    async def get_statistics(self) -> dict:
        """Get VAD statistics."""
        async with self._lock:
            speech_rate = (
                (self._speech_frames / self._frames_processed)
                if self._frames_processed > 0
                else 0.0
            )
            silence_rate = (
                (self._silence_frames / self._frames_processed)
                if self._frames_processed > 0
                else 0.0
            )

            return {
                "frames_processed": self._frames_processed,
                "speech_frames": self._speech_frames,
                "silence_frames": self._silence_frames,
                "speech_rate": speech_rate,
                "silence_rate": silence_rate,
                "last_confidence": self._last_confidence,
                "average_latency_ms": await self.get_latency_ms(),
                "consecutive_speech_frames": self._consecutive_speech_frames,
                "consecutive_silence_frames": self._consecutive_silence_frames,
            }
