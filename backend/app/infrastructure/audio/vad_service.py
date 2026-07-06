"""
Pipeline Integration - Part 5

Integrated VAD service combining all components.
Connects to audio pipeline and publishes speech events.

Components:
  - SileroVAD (inference)
  - SpeechDetector (state machine)
  - VoiceSegmenter (accumulation)
  - NoiseFilter (false positive filtering)

Events Published:
  - SpeechStarted
  - SpeechContinued
  - SpeechSegment (complete segment)
  - SpeechEnded
  - SilenceDetected
"""

import asyncio
import logging
from typing import Optional, Callable
from datetime import datetime

from .vad_silero import SileroVAD, SileroVADConfig
from .vad_detector import SpeechDetector, SpeechState
from .vad_segmenter import VoiceSegmenter, SegmentationConfig, SpeechSegment
from .vad_noise_filter import NoiseFilter, NoiseFilterConfig
from .vad import VADResult

logger = logging.getLogger(__name__)


class IntegratedVADService:
    """
    Integrated VAD service combining all components.
    Manages speech detection, segmentation, and filtering.
    """

    def __init__(
        self,
        stream_id: str,
        vad_config: Optional[SileroVADConfig] = None,
        segmentation_config: Optional[SegmentationConfig] = None,
        noise_config: Optional[NoiseFilterConfig] = None,
    ):
        """Initialize integrated VAD service."""
        self.stream_id = stream_id

        # Components
        self.vad = SileroVAD(vad_config or SileroVADConfig())
        self.detector = SpeechDetector(
            stream_id=stream_id,
            speech_threshold=(vad_config or SileroVADConfig()).threshold_speech,
            silence_threshold=(vad_config or SileroVADConfig()).threshold_silence,
        )
        self.segmenter = VoiceSegmenter(
            stream_id=stream_id,
            config=segmentation_config or SegmentationConfig(),
        )
        self.noise_filter = NoiseFilter(
            stream_id=stream_id,
            config=noise_config or NoiseFilterConfig(),
        )

        # Event handlers
        self._event_handlers: dict = {}

        # State tracking
        self._running = False
        self._current_segment_start_time: Optional[datetime] = None

        # Statistics
        self.total_frames_processed = 0
        self.segments_produced = 0

        # Lock
        self._lock = asyncio.Lock()

        logger.info(f"IntegratedVADService initialized for stream {stream_id}")

    async def start(self, sample_rate: int, channels: int) -> None:
        """Start VAD service."""
        await self.vad.start(sample_rate, channels)
        self.segmenter._audio_sample_rate = sample_rate
        self.segmenter._audio_channels = channels
        self._running = True
        logger.info(f"IntegratedVADService started (sample_rate: {sample_rate})")

    async def stop(self) -> None:
        """Stop VAD service."""
        await self.vad.stop()
        self._running = False
        logger.info(f"IntegratedVADService stopped")

    async def process_chunk(
        self,
        audio_chunk: bytes,
        timestamp: Optional[datetime] = None,
    ) -> Optional[SpeechSegment]:
        """
        Process audio chunk through full VAD pipeline.

        Returns:
            Completed SpeechSegment if one was finalized, None otherwise
        """
        if not self._running:
            raise RuntimeError("VAD service not started")

        if timestamp is None:
            timestamp = datetime.now()

        async with self._lock:
            # Step 1: Run Silero VAD
            vad_result = await self.vad.process_chunk(audio_chunk)
            self.total_frames_processed += 1

            # Step 2: Filter noise
            is_noise = await self.noise_filter.is_noise(
                audio_chunk,
                vad_result.confidence,
            )

            if is_noise:
                logger.debug(f"Stream {self.stream_id}: Noise filtered")
                # Even if noise, still check detector for state transitions
                await self.detector.process_vad_result(vad_result)
                return None

            # Step 3: Update speech detector
            old_state = await self.detector.get_state()
            transition = await self.detector.process_vad_result(vad_result)
            new_state = await self.detector.get_state()

            # Step 4: Publish events on state transitions
            if transition:
                if transition == SpeechState.SPEECH:
                    await self._publish_event("SpeechStarted", {"confidence": vad_result.confidence})
                    self._current_segment_start_time = timestamp

                elif transition == SpeechState.SPEECH_ENDED:
                    await self._publish_event("SpeechEnded", {"confidence": vad_result.confidence})

                elif transition == SpeechState.SILENCE:
                    await self._publish_event("SilenceDetected", {})

            # Step 5: Accumulate into segments
            completed_segment = None

            if new_state in [SpeechState.SPEECH, SpeechState.SPEECH_STARTING]:
                completed_segment = await self.segmenter.add_speech_frame(
                    audio_chunk, timestamp
                )

            elif new_state in [SpeechState.SILENCE, SpeechState.SPEECH_ENDING]:
                completed_segment = await self.segmenter.add_silence_frame(
                    audio_chunk, timestamp
                )

            # Step 6: Publish segment event if completed
            if completed_segment:
                self.segments_produced += 1
                await self._publish_event(
                    "SpeechSegment",
                    {
                        "segment_id": completed_segment.segment_id,
                        "duration_ms": completed_segment.duration_ms,
                        "audio_size": len(completed_segment.audio_data),
                    },
                )
                logger.info(
                    f"Stream {self.stream_id}: Segment produced "
                    f"(id: {completed_segment.segment_id}, "
                    f"duration: {completed_segment.duration_ms:.0f}ms)"
                )
                return completed_segment

            # Step 7: Publish continuous speech event
            elif new_state == SpeechState.SPEECH:
                await self._publish_event(
                    "SpeechContinued",
                    {
                        "confidence": vad_result.confidence,
                        "segment_duration_ms": await self.segmenter.get_current_segment_duration_ms(),
                    },
                )

            return None

    async def force_end_segment(self) -> Optional[SpeechSegment]:
        """Force end of current segment (stream ending)."""
        async with self._lock:
            segment = await self.segmenter.force_segment_end()
            if segment:
                self.segments_produced += 1
                await self._publish_event(
                    "SpeechSegment",
                    {
                        "segment_id": segment.segment_id,
                        "duration_ms": segment.duration_ms,
                        "audio_size": len(segment.audio_data),
                    },
                )
            return segment

    def subscribe_event(self, event_type: str, handler: Callable) -> None:
        """Subscribe to VAD event."""
        if event_type not in self._event_handlers:
            self._event_handlers[event_type] = []
        self._event_handlers[event_type].append(handler)
        logger.debug(f"Subscribed to event: {event_type}")

    async def _publish_event(self, event_type: str, data: dict) -> None:
        """Publish event to subscribers."""
        if event_type not in self._event_handlers:
            return

        event = {
            "type": event_type,
            "stream_id": self.stream_id,
            "timestamp": datetime.now().isoformat(),
            **data,
        }

        for handler in self._event_handlers[event_type]:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(event)
                else:
                    handler(event)
            except Exception as e:
                logger.error(f"Error in event handler: {e}")

    async def get_summary(self) -> dict:
        """Get service summary."""
        async with self._lock:
            vad_stats = await self.vad.get_statistics()
            detector_stats = await self.detector.get_statistics()
            segmenter_stats = await self.segmenter.get_statistics()
            noise_stats = await self.noise_filter.get_statistics()

            return {
                "stream_id": self.stream_id,
                "running": self._running,
                "total_frames_processed": self.total_frames_processed,
                "segments_produced": self.segments_produced,
                "vad": vad_stats,
                "detector": detector_stats,
                "segmenter": segmenter_stats,
                "noise_filter": noise_stats,
            }
