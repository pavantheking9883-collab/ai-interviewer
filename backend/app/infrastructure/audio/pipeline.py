"""
Audio Pipeline - Part 7

Orchestrates audio frame processing through the transport layer.

Pipeline: WebSocket → FrameDecoder → Buffer → StreamController → VAD Interface → EventBus

No AI processing. Pure transport and coordination.
"""

import asyncio
import logging
from typing import Optional, Callable
from dataclasses import dataclass
from datetime import datetime

from .protocol import AudioFrame, AudioMessageType, AudioCodec
from .buffers import AudioBufferPool
from .stream_controller import AudioStreamController, StreamState
from .session import AudioSession
from .vad import IVADService, VADServiceStub
from .codec import get_codec_registry

logger = logging.getLogger(__name__)


@dataclass
class PipelineConfig:
    """Configuration for audio pipeline."""

    buffer_frames: int = 512  # Max frames in buffer
    buffer_frame_size: int = 4096  # Max bytes per frame
    frame_timeout_sec: float = 30.0  # Stream timeout
    vad_enabled: bool = False  # Enable VAD processing
    enable_flow_control: bool = True  # Enable backpressure


class AudioPipeline:
    """
    Audio pipeline: receives frames, buffers, controls flow, publishes events.
    No audio processing, only transport coordination.
    """

    def __init__(
        self,
        stream_id: str,
        session_id: str,
        user_id: str,
        codec: AudioCodec,
        sample_rate: int,
        bit_depth: int,
        channels: int,
        config: Optional[PipelineConfig] = None,
        vad_service: Optional[IVADService] = None,
        event_bus: Optional[object] = None,
    ):
        """Initialize audio pipeline."""
        self.stream_id = stream_id
        self.session_id = session_id
        self.user_id = user_id

        # Configuration
        self.config = config or PipelineConfig()

        # Components
        self.buffers = AudioBufferPool(
            stream_id=stream_id,
            max_frames=self.config.buffer_frames,
            frame_size=self.config.buffer_frame_size,
        )

        self.controller = AudioStreamController(stream_id=stream_id)

        self.session = AudioSession(
            stream_id=stream_id,
            session_id=session_id,
            user_id=user_id,
            codec=codec,
            sample_rate=sample_rate,
            bit_depth=bit_depth,
            channels=channels,
        )

        # VAD service (stub if not provided)
        self.vad = vad_service or (VADServiceStub() if self.config.vad_enabled else None)

        # Event bus for publishing events
        self.event_bus = event_bus

        # Frame tracking for flow control
        self._expected_sequence = 0
        self._seen_sequences = set()
        self._last_chunk_time: Optional[float] = None

        # Processing callbacks
        self._frame_handlers: dict[AudioMessageType, Callable] = {
            AudioMessageType.AUDIO_STREAM_START: self._handle_stream_start,
            AudioMessageType.AUDIO_CHUNK: self._handle_audio_chunk,
            AudioMessageType.AUDIO_STREAM_END: self._handle_stream_end,
            AudioMessageType.AUDIO_CANCEL: self._handle_audio_cancel,
            AudioMessageType.HEARTBEAT: self._handle_heartbeat,
        }

    async def process_frame(self, frame: AudioFrame) -> bool:
        """
        Process incoming audio frame through the pipeline.

        Args:
            frame: Audio frame to process

        Returns:
            True if frame processed successfully
        """
        if not frame.validate():
            logger.warning(f"Invalid frame received for stream {self.stream_id}")
            await self._publish_event("AudioError", {"error": "Invalid frame"})
            return False

        # Route to handler based on message type
        handler = self._frame_handlers.get(frame.header.message_type)
        if handler is None:
            logger.warning(
                f"No handler for message type {frame.header.message_type}"
            )
            return False

        try:
            return await handler(frame)
        except Exception as e:
            logger.error(f"Error processing frame: {e}")
            await self.controller.error(f"Frame processing error: {e}")
            await self._publish_event("AudioError", {"error": str(e)})
            return False

    async def _handle_stream_start(self, frame: AudioFrame) -> bool:
        """Handle AUDIO_STREAM_START message."""
        logger.info(f"Stream {self.stream_id} starting")

        if not await self.controller.start():
            logger.warning(f"Cannot start stream {self.stream_id} (invalid state)")
            return False

        # Initialize VAD if enabled
        if self.vad and self.config.vad_enabled:
            try:
                await self.vad.start(
                    self.session.sample_rate,
                    self.session.channels,
                )
            except Exception as e:
                logger.warning(f"Failed to start VAD: {e}")

        await self.session.start()
        await self.controller.streaming()

        # Reset frame tracking
        self._expected_sequence = frame.header.sequence_number + 1
        self._seen_sequences.clear()
        self._last_chunk_time = None

        await self._publish_event("AudioStarted", {
            "stream_id": self.stream_id,
            "codec": frame.header.codec.name,
            "sample_rate": frame.header.sample_rate,
            "channels": frame.header.channels,
        })

        return True

    async def _handle_audio_chunk(self, frame: AudioFrame) -> bool:
        """Handle AUDIO_CHUNK message."""
        # Flow control: check sequence
        if not await self._validate_sequence(frame.header.sequence_number):
            await self._publish_event("AudioError", {"error": "Sequence error"})
            return False

        # Enqueue to buffer
        enqueued = await self.buffers.incoming.enqueue(frame.payload, timeout_ms=5000)
        if not enqueued:
            logger.warning(f"Failed to enqueue frame for stream {self.stream_id}")
            await self._publish_event("AudioOverflow", {"stream_id": self.stream_id})
            return False

        # Update session metrics
        await self.session.record_chunk(
            chunk_size=len(frame.payload),
            sequence_number=frame.header.sequence_number,
            timestamp_ms=frame.header.timestamp,
        )

        # Process through VAD if enabled
        if self.vad and self.config.vad_enabled:
            try:
                vad_result = await self.vad.process_chunk(frame.payload)
                await self._publish_event("AudioActivityDetected", {
                    "stream_id": self.stream_id,
                    "activity": vad_result.state.value,
                    "confidence": vad_result.confidence,
                })
            except Exception as e:
                logger.warning(f"VAD processing error: {e}")

        # Update last chunk time
        self._last_chunk_time = frame.header.timestamp

        await self._publish_event("AudioChunkReceived", {
            "stream_id": self.stream_id,
            "size": len(frame.payload),
            "sequence": frame.header.sequence_number,
        })

        return True

    async def _handle_stream_end(self, frame: AudioFrame) -> bool:
        """Handle AUDIO_STREAM_END message."""
        logger.info(f"Stream {self.stream_id} ending")

        if not await self.controller.stop():
            logger.warning(f"Cannot stop stream {self.stream_id} (invalid state)")
            return False

        await self.session.end()

        # Cleanup VAD
        if self.vad:
            try:
                await self.vad.stop()
            except Exception as e:
                logger.warning(f"Error stopping VAD: {e}")

        summary = await self.session.get_summary()
        await self._publish_event("AudioEnded", summary)

        return True

    async def _handle_audio_cancel(self, frame: AudioFrame) -> bool:
        """Handle AUDIO_CANCEL message."""
        logger.info(f"Stream {self.stream_id} cancelled")

        if not await self.controller.cancel():
            logger.warning(f"Cannot cancel stream {self.stream_id}")
            return False

        await self.buffers.flush_all()
        await self._publish_event("AudioCancelled", {"stream_id": self.stream_id})

        return True

    async def _handle_heartbeat(self, frame: AudioFrame) -> bool:
        """Handle HEARTBEAT message."""
        # Just acknowledge, no processing needed
        return True

    async def _validate_sequence(self, sequence_number: int) -> bool:
        """
        Validate frame sequence for flow control.

        Detects: duplicates, missing packets, out-of-order.
        """
        # Check for duplicate
        if sequence_number in self._seen_sequences:
            await self.session.record_duplicate()
            logger.warning(f"Duplicate sequence {sequence_number}")
            return False

        self._seen_sequences.add(sequence_number)

        # Check for missing packets
        missing = sequence_number - self._expected_sequence
        if missing > 0:
            await self.session.record_packet_loss(missing, 0)
            logger.warning(f"Missing {missing} packets (expected {self._expected_sequence}, got {sequence_number})")

        # Check for out-of-order
        if sequence_number < self._expected_sequence:
            await self.session.record_out_of_order()
            logger.warning(f"Out-of-order sequence {sequence_number} (expected {self._expected_sequence})")
            return False

        self._expected_sequence = sequence_number + 1

        return True

    async def _publish_event(self, event_type: str, data: dict) -> None:
        """Publish event to event bus."""
        if self.event_bus is None:
            return

        try:
            event = {
                "type": f"Audio{event_type}",
                "stream_id": self.stream_id,
                "session_id": self.session_id,
                "timestamp": datetime.now().isoformat(),
                **data,
            }

            # Try to publish to event bus
            if hasattr(self.event_bus, "publish"):
                await self.event_bus.publish(f"audio:{self.stream_id}", event)
        except Exception as e:
            logger.error(f"Failed to publish event: {e}")

    async def get_buffer_status(self) -> dict:
        """Get current buffer status."""
        return await self.buffers.get_status()

    async def get_stream_state(self) -> dict:
        """Get current stream state."""
        return {
            "stream_id": self.stream_id,
            "state": (await self.controller.get_state()).value,
            "active": self.controller.is_active(),
            "error": self.controller.get_error_reason(),
        }

    async def get_session_summary(self) -> dict:
        """Get session summary."""
        return await self.session.get_summary()
