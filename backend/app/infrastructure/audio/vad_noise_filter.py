"""
Noise Handling - Part 4

Filters false positives from background noise.
Detects and ignores: keyboard clicks, mouse clicks, fan noise, brief spikes.

Strategies:
  - Energy-based filtering
  - Duration-based filtering
  - Spectral analysis (future)
  - Machine learning (future)
"""

import logging
import numpy as np
from dataclasses import dataclass
from typing import Optional
import asyncio

logger = logging.getLogger(__name__)


@dataclass
class NoiseFilterConfig:
    """Configuration for noise filtering."""

    # Energy thresholds
    spike_detection_threshold: float = 2.0  # Peaks > 2x avg are suspicious
    noise_energy_multiplier: float = 0.1  # Noise floor relative to average
    min_noise_duration_samples: int = 100  # Min samples to be considered noise

    # Duration constraints
    min_speech_duration_ms: float = 100.0  # Min milliseconds for speech
    max_click_duration_ms: float = 50.0  # Max milliseconds for click noise

    # Spectral filtering (reserved)
    use_spectral_analysis: bool = False


class NoiseFilter:
    """
    Filters false positives in VAD output.
    Reduces false alarms from background noise.
    """

    def __init__(
        self,
        stream_id: str,
        config: Optional[NoiseFilterConfig] = None,
    ):
        """Initialize noise filter."""
        self.stream_id = stream_id
        self.config = config or NoiseFilterConfig()

        # Statistics
        self.false_positives_filtered = 0
        self.noise_spikes_detected = 0
        self.brief_sounds_filtered = 0

        # History for energy analysis
        self._energy_history = []
        self._max_energy_history = 100

        # Lock
        self._lock = asyncio.Lock()

        logger.info(f"NoiseFilter initialized for stream {stream_id}")

    async def is_noise(
        self,
        audio_chunk: bytes,
        confidence: float,
        duration_ms: Optional[float] = None,
    ) -> bool:
        """
        Determine if audio chunk is noise.

        Args:
            audio_chunk: Raw audio data
            confidence: VAD confidence score
            duration_ms: Optional duration of suspected speech (ms)

        Returns:
            True if detected as noise, False if likely speech
        """
        async with self._lock:
            # Energy-based filtering
            if await self._is_energy_spike(audio_chunk):
                self.noise_spikes_detected += 1
                logger.debug(f"Stream {self.stream_id}: Noise spike detected")
                return True

            # Duration-based filtering
            if duration_ms is not None:
                if duration_ms < self.config.max_click_duration_ms:
                    # Brief sounds are often clicks/taps
                    self.brief_sounds_filtered += 1
                    logger.debug(
                        f"Stream {self.stream_id}: Brief sound filtered "
                        f"({duration_ms:.0f}ms < {self.config.max_click_duration_ms}ms)"
                    )
                    return True

            # Confidence-based filtering
            if confidence < 0.4:  # Very low confidence often indicates noise
                self.false_positives_filtered += 1
                logger.debug(
                    f"Stream {self.stream_id}: Low confidence filtered "
                    f"(confidence: {confidence:.2f})"
                )
                return True

            return False

    async def _is_energy_spike(self, audio_chunk: bytes) -> bool:
        """
        Detect if chunk contains energy spike (noise).

        Noise characteristics:
          - Brief duration
          - High peak-to-average ratio
          - Unusual spectral characteristics
        """
        if len(audio_chunk) == 0:
            return False

        try:
            # Convert to numpy array
            audio_np = np.frombuffer(audio_chunk, dtype=np.int16)

            # Calculate energy
            energy = np.sum(audio_np**2) / len(audio_np)
            rms = np.sqrt(energy)

            # Track energy history
            self._energy_history.append(energy)
            if len(self._energy_history) > self._max_energy_history:
                self._energy_history.pop(0)

            # Calculate average energy (noise floor)
            if len(self._energy_history) > 10:
                avg_energy = np.mean(self._energy_history)
                threshold = (
                    avg_energy * self.config.spike_detection_threshold
                )

                # Check if this is a spike
                if energy > threshold and energy > avg_energy * 2:
                    logger.debug(
                        f"Stream {self.stream_id}: Energy spike "
                        f"(energy: {energy:.0f}, threshold: {threshold:.0f})"
                    )
                    return True

            return False

        except Exception as e:
            logger.error(f"Error in noise detection: {e}")
            return False

    async def get_statistics(self) -> dict:
        """Get noise filter statistics."""
        async with self._lock:
            return {
                "stream_id": self.stream_id,
                "false_positives_filtered": self.false_positives_filtered,
                "noise_spikes_detected": self.noise_spikes_detected,
                "brief_sounds_filtered": self.brief_sounds_filtered,
                "total_filtered": (
                    self.false_positives_filtered
                    + self.noise_spikes_detected
                    + self.brief_sounds_filtered
                ),
            }

    async def reset(self) -> None:
        """Reset filter statistics."""
        async with self._lock:
            self.false_positives_filtered = 0
            self.noise_spikes_detected = 0
            self.brief_sounds_filtered = 0
            self._energy_history.clear()
            logger.info(f"NoiseFilter reset for stream {self.stream_id}")
