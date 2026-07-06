"""
Voice Segmentation - Part 3

Accumulates audio frames into complete speech segments.
Handles silence periods and produces segment boundaries.

Configuration:
  - minimum_speech_duration_ms
  - minimum_silence_duration_ms
  - maximum_segment_duration_ms
"""

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class SpeechSegment:
    """A complete speech segment."""

    segment_id: int
    stream_id: str
    start_time: datetime
    end_time: datetime
    audio_data: bytearray = field(default_factory=bytearray)
    sample_rate: int = 16000
    channels: int = 1
    bit_depth: int = 16

    @property
    def duration_ms(self) -> float:
        """Get segment duration in milliseconds."""
        return (self.end_time - self.start_time).total_seconds() * 1000

    @property
    def duration_samples(self) -> int:
        """Get segment duration in audio samples."""
        bytes_per_sample = self.channels * self.bit_depth // 8
        if bytes_per_sample == 0:
            return 0
        return len(self.audio_data) // bytes_per_sample

    def to_bytes(self) -> bytes:
        """Get segment audio as bytes."""
        return bytes(self.audio_data)

    def to_dict(self) -> dict:
        """Serialize segment metadata."""
        return {
            "segment_id": self.segment_id,
            "stream_id": self.stream_id,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat(),
            "duration_ms": self.duration_ms,
            "audio_size": len(self.audio_data),
            "sample_rate": self.sample_rate,
            "channels": self.channels,
        }


@dataclass
class SegmentationConfig:
    """Configuration for voice segmentation."""

    minimum_speech_duration_ms: float = 100.0  # Min duration to consider speech
    minimum_silence_duration_ms: float = 200.0  # Min silence to end segment
    maximum_segment_duration_ms: float = 30000.0  # Max 30 seconds per segment
    buffer_increment_ms: int = 100  # Check for segment every 100ms


class VoiceSegmenter:
    """
    Accumulates audio frames into speech segments.
    Manages silence detection and segment boundaries.
    """

    def __init__(
        self,
        stream_id: str,
        config: Optional[SegmentationConfig] = None,
    ):
        """Initialize voice segmenter."""
        self.stream_id = stream_id
        self.config = config or SegmentationConfig()

        # Segment tracking
        self._current_segment: Optional[SpeechSegment] = None
        self._segment_counter = 0
        self._completed_segments: List[SpeechSegment] = []
        self._max_completed_history = 100

        # Timing
        self._silence_start_time: Optional[datetime] = None
        self._speech_start_time: Optional[datetime] = None

        # Buffers
        self._silence_buffer: bytearray = bytearray()
        self._audio_sample_rate = 16000
        self._audio_channels = 1
        self._audio_bit_depth = 16

        # Statistics
        self.total_frames_buffered = 0
        self.total_segments_completed = 0

        # Lock
        self._lock = asyncio.Lock()

        logger.info(f"VoiceSegmenter initialized for stream {stream_id}")

    async def add_speech_frame(self, audio_data: bytes, timestamp: datetime) -> Optional[SpeechSegment]:
        """
        Add audio frame during detected speech.

        Returns:
            Completed segment if boundaries detected, None otherwise
        """
        async with self._lock:
            # Initialize segment if needed
            if self._current_segment is None:
                self._segment_counter += 1
                self._current_segment = SpeechSegment(
                    segment_id=self._segment_counter,
                    stream_id=self.stream_id,
                    start_time=timestamp,
                    end_time=timestamp,
                    sample_rate=self._audio_sample_rate,
                    channels=self._audio_channels,
                    bit_depth=self._audio_bit_depth,
                )
                self._speech_start_time = timestamp
                logger.debug(
                    f"Stream {self.stream_id}: Speech segment #{self._segment_counter} started"
                )

            # Add audio to current segment
            self._current_segment.audio_data.extend(audio_data)
            self._current_segment.end_time = timestamp
            self._silence_buffer.clear()  # Clear silence buffer on new speech
            self._silence_start_time = None
            self.total_frames_buffered += 1

            # Check for max duration exceeded
            if self._current_segment.duration_ms > self.config.maximum_segment_duration_ms:
                logger.warning(
                    f"Stream {self.stream_id}: Segment #{self._current_segment.segment_id} "
                    f"exceeded max duration ({self._current_segment.duration_ms:.0f}ms)"
                )
                return await self._finalize_segment()

            return None

    async def add_silence_frame(
        self, audio_data: bytes, timestamp: datetime
    ) -> Optional[SpeechSegment]:
        """
        Add audio frame during detected silence.

        Returns:
            Completed segment if silence duration exceeded threshold
        """
        async with self._lock:
            if self._current_segment is None:
                # No active segment, ignore silence
                return None

            # Start silence tracking
            if self._silence_start_time is None:
                self._silence_start_time = timestamp
                logger.debug(f"Stream {self.stream_id}: Silence started")

            # Buffer silence frames
            self._silence_buffer.extend(audio_data)

            # Check if silence duration exceeded threshold
            silence_duration = (timestamp - self._silence_start_time).total_seconds() * 1000

            if silence_duration >= self.config.minimum_silence_duration_ms:
                logger.debug(
                    f"Stream {self.stream_id}: Silence duration exceeded "
                    f"({silence_duration:.0f}ms >= {self.config.minimum_silence_duration_ms}ms)"
                )

                # Add buffered silence to segment (for context)
                self._current_segment.audio_data.extend(self._silence_buffer)
                self._current_segment.end_time = timestamp

                return await self._finalize_segment()

            return None

    async def _finalize_segment(self) -> Optional[SpeechSegment]:
        """Finalize and return current segment."""
        if self._current_segment is None:
            return None

        segment = self._current_segment

        # Validate segment
        if segment.duration_ms < self.config.minimum_speech_duration_ms:
            logger.debug(
                f"Stream {self.stream_id}: Segment #{segment.segment_id} "
                f"too short ({segment.duration_ms:.0f}ms), discarding"
            )
            self._current_segment = None
            return None

        # Store in history
        self._completed_segments.append(segment)
        if len(self._completed_segments) > self._max_completed_history:
            self._completed_segments.pop(0)

        self.total_segments_completed += 1

        logger.info(
            f"Stream {self.stream_id}: Segment #{segment.segment_id} completed "
            f"({segment.duration_ms:.0f}ms, {len(segment.audio_data)} bytes)"
        )

        # Reset for next segment
        self._current_segment = None
        self._silence_buffer.clear()
        self._silence_start_time = None
        self._speech_start_time = None

        return segment

    async def force_segment_end(self) -> Optional[SpeechSegment]:
        """Force end of current segment (e.g., stream ending)."""
        async with self._lock:
            return await self._finalize_segment()

    async def get_current_segment_duration_ms(self) -> float:
        """Get duration of current segment being buffered."""
        async with self._lock:
            if self._current_segment is None:
                return 0.0
            return self._current_segment.duration_ms

    async def get_completed_segments(
        self, limit: int = 10
    ) -> List[SpeechSegment]:
        """Get recently completed segments."""
        async with self._lock:
            return self._completed_segments[-limit:]

    async def get_statistics(self) -> dict:
        """Get segmenter statistics."""
        async with self._lock:
            current_duration = (
                self._current_segment.duration_ms
                if self._current_segment
                else 0.0
            )

            completed_durations = [s.duration_ms for s in self._completed_segments]
            avg_duration = (
                sum(completed_durations) / len(completed_durations)
                if completed_durations
                else 0.0
            )

            return {
                "stream_id": self.stream_id,
                "total_segments_completed": self.total_segments_completed,
                "current_segment_duration_ms": current_duration,
                "average_segment_duration_ms": avg_duration,
                "total_frames_buffered": self.total_frames_buffered,
                "segments_in_history": len(self._completed_segments),
            }

    async def reset(self) -> None:
        """Reset segmenter for new session."""
        async with self._lock:
            self._current_segment = None
            self._silence_buffer.clear()
            self._silence_start_time = None
            self._speech_start_time = None
            logger.info(f"VoiceSegmenter reset for stream {self.stream_id}")
