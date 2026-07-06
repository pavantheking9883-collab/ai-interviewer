"""
Audio Transport Layer Tests - Part 12

Comprehensive test suite for:
- Audio protocol serialization/deserialization
- Async circular buffers
- Stream controller state machine
- Audio session metrics
- Codec abstraction
- Audio pipeline
- Flow control and packet ordering
- Performance and monitoring
"""

import pytest
import asyncio
from app.infrastructure.audio import (
    AudioFrame,
    AudioCodec,
    AudioMessageType,
    AsyncCircularBuffer,
    BufferOverflowStrategy,
    AudioStreamController,
    StreamState,
    AudioSession,
    PCM16Codec,
    CodecRegistry,
    AudioPipeline,
    PipelineConfig,
    FlowController,
    ProcessingPipeline,
    AudioMetricsCollector,
)


# ============================================================================
# Protocol Tests
# ============================================================================


class TestAudioProtocol:
    """Test binary audio protocol."""

    def test_frame_creation_start(self):
        """Test creating AUDIO_STREAM_START frame."""
        frame = AudioFrame.create_start_frame(
            session_id="test-session",
            sequence=0,
            codec=AudioCodec.PCM16,
            sample_rate=16000,
            channels=1,
        )

        assert frame.header.message_type == AudioMessageType.AUDIO_STREAM_START
        assert frame.header.session_id == "test-session"
        assert frame.header.sequence_number == 0
        assert frame.header.codec == AudioCodec.PCM16
        assert frame.header.sample_rate == 16000
        assert frame.header.channels == 1
        assert len(frame.payload) == 0

    def test_frame_creation_chunk(self):
        """Test creating AUDIO_CHUNK frame."""
        audio_data = b"\x00\x01\x02\x03" * 100  # 400 bytes
        frame = AudioFrame.create_chunk_frame(
            session_id="test-session",
            sequence=1,
            timestamp=1000,
            audio_data=audio_data,
            codec=AudioCodec.PCM16,
            sample_rate=16000,
            channels=1,
        )

        assert frame.header.message_type == AudioMessageType.AUDIO_CHUNK
        assert frame.header.sequence_number == 1
        assert frame.header.timestamp == 1000
        assert frame.header.payload_size == len(audio_data)
        assert len(frame.payload) == len(audio_data)

    def test_frame_serialization_deserialization(self):
        """Test frame binary serialization and deserialization."""
        original = AudioFrame.create_chunk_frame(
            session_id="test-session",
            sequence=42,
            timestamp=5000,
            audio_data=b"test-audio-data",
            codec=AudioCodec.PCM16,
            sample_rate=16000,
            channels=1,
        )

        # Serialize
        binary = original.to_bytes()
        assert isinstance(binary, bytes)
        assert len(binary) > 40  # Header + payload

        # Deserialize
        restored = AudioFrame.from_bytes(binary)
        assert restored is not None
        assert restored.header.session_id == "test-session"
        assert restored.header.sequence_number == 42
        assert restored.header.timestamp == 5000
        assert restored.header.codec == AudioCodec.PCM16
        assert restored.payload == b"test-audio-data"

    def test_frame_validation(self):
        """Test frame validation."""
        frame = AudioFrame.create_start_frame(
            session_id="test",
            sequence=0,
        )
        assert frame.validate()

        # Create invalid frame with mismatched payload size
        frame.header.payload_size = 999  # Wrong size
        assert not frame.validate()


# ============================================================================
# Buffer Tests
# ============================================================================


class TestAsyncCircularBuffer:
    """Test async circular buffers."""

    @pytest.mark.asyncio
    async def test_enqueue_dequeue(self):
        """Test basic enqueue/dequeue."""
        buffer = AsyncCircularBuffer(max_frames=10, frame_size=1024)

        # Enqueue
        assert await buffer.enqueue(b"frame1")
        assert await buffer.enqueue(b"frame2")
        assert await buffer.size() == 2

        # Dequeue
        data1 = await buffer.dequeue(timeout_ms=100)
        assert data1 == b"frame1"
        assert await buffer.size() == 1

        data2 = await buffer.dequeue(timeout_ms=100)
        assert data2 == b"frame2"
        assert await buffer.size() == 0

    @pytest.mark.asyncio
    async def test_buffer_overflow(self):
        """Test buffer overflow handling."""
        buffer = AsyncCircularBuffer(
            max_frames=3,
            overflow_strategy=BufferOverflowStrategy.DROP_OLDEST,
        )

        # Fill buffer
        for i in range(3):
            assert await buffer.enqueue(f"frame{i}".encode())

        # Overflow: should drop oldest
        assert await buffer.enqueue(b"frame3")
        assert await buffer.size() == 3

        # First frame should be dropped
        data = await buffer.dequeue(timeout_ms=100)
        assert data == b"frame1"  # Oldest remaining

    @pytest.mark.asyncio
    async def test_peek(self):
        """Test non-destructive peek."""
        buffer = AsyncCircularBuffer(max_frames=5)

        await buffer.enqueue(b"frame1")
        await buffer.enqueue(b"frame2")
        await buffer.enqueue(b"frame3")

        # Peek without removing
        data = await buffer.peek(offset=0)
        assert data == b"frame1"
        assert await buffer.size() == 3  # Still 3

        # Peek at different offset
        data = await buffer.peek(offset=1)
        assert data == b"frame2"

    @pytest.mark.asyncio
    async def test_flush(self):
        """Test buffer flush."""
        buffer = AsyncCircularBuffer(max_frames=10)

        for i in range(5):
            await buffer.enqueue(f"frame{i}".encode())

        assert await buffer.size() == 5

        # Flush all
        dropped = await buffer.flush()
        assert dropped == 5
        assert await buffer.size() == 0


# ============================================================================
# Stream Controller Tests
# ============================================================================


class TestAudioStreamController:
    """Test stream controller state machine."""

    @pytest.mark.asyncio
    async def test_state_transitions(self):
        """Test valid state transitions."""
        controller = AudioStreamController("stream-1")

        assert await controller.get_state() == StreamState.IDLE

        # IDLE -> STARTING
        assert await controller.start()
        assert await controller.get_state() == StreamState.STARTING

        # STARTING -> STREAMING
        assert await controller.streaming()
        assert await controller.get_state() == StreamState.STREAMING

        # STREAMING -> PAUSED
        assert await controller.pause()
        assert await controller.get_state() == StreamState.PAUSED

        # PAUSED -> STREAMING
        assert await controller.resume()
        assert await controller.get_state() == StreamState.STREAMING

        # STREAMING -> STOPPED
        assert await controller.stop()
        assert await controller.get_state() == StreamState.STOPPED

    @pytest.mark.asyncio
    async def test_invalid_transitions(self):
        """Test that invalid transitions are rejected."""
        controller = AudioStreamController("stream-1")

        assert await controller.get_state() == StreamState.IDLE

        # Cannot pause from IDLE
        assert not await controller.pause()
        assert await controller.get_state() == StreamState.IDLE

    @pytest.mark.asyncio
    async def test_error_state(self):
        """Test error state transition."""
        controller = AudioStreamController("stream-1")

        await controller.start()
        await controller.streaming()

        # Transition to error
        assert await controller.error("Test error")
        assert await controller.get_state() == StreamState.ERROR
        assert controller.get_error_reason() == "Test error"

    @pytest.mark.asyncio
    async def test_reset(self):
        """Test stream reset."""
        controller = AudioStreamController("stream-1")

        await controller.start()
        await controller.streaming()
        await controller.stop()

        # Reset to IDLE
        assert await controller.reset()
        assert await controller.get_state() == StreamState.IDLE


# ============================================================================
# Session Tests
# ============================================================================


class TestAudioSession:
    """Test audio session metrics."""

    @pytest.mark.asyncio
    async def test_session_creation(self):
        """Test session creation and initialization."""
        session = AudioSession(
            stream_id="stream-1",
            session_id="session-1",
            user_id="user-1",
            codec=AudioCodec.PCM16,
            sample_rate=16000,
            bit_depth=16,
            channels=1,
        )

        assert session.stream_id == "stream-1"
        assert session.session_id == "session-1"
        assert session.user_id == "user-1"
        assert session.codec == AudioCodec.PCM16

    @pytest.mark.asyncio
    async def test_session_metrics(self):
        """Test session metric recording."""
        session = AudioSession(
            stream_id="stream-1",
            session_id="session-1",
            user_id="user-1",
            codec=AudioCodec.PCM16,
            sample_rate=16000,
            bit_depth=16,
            channels=1,
        )

        await session.start()

        # Record chunk
        await session.record_chunk(
            chunk_size=1024,
            sequence_number=1,
            timestamp_ms=1000.0,
        )

        assert session.bytes_received == 1024
        assert session.frames_received == 1

        # Record latency
        await session.record_latency(15.5)
        assert session.latency_stats.min_ms == 15.5

        await session.end()

        summary = await session.get_summary()
        assert summary["bytes_received"] == 1024
        assert summary["frames_received"] == 1


# ============================================================================
# Codec Tests
# ============================================================================


class TestCodecAbstraction:
    """Test codec abstraction and registry."""

    def test_codec_registry(self):
        """Test codec registry."""
        registry = CodecRegistry()

        # Get PCM16 codec
        codec = registry.get_codec(AudioCodec.PCM16)
        assert codec is not None
        assert isinstance(codec, PCM16Codec)

        # List codecs
        codecs = registry.list_codecs()
        assert len(codecs) > 0
        assert any(c.codec == AudioCodec.PCM16 for c in codecs)

    @pytest.mark.asyncio
    async def test_pcm16_codec(self):
        """Test PCM16 codec."""
        codec = PCM16Codec()

        # Validate frame
        assert codec.validate_frame(b"\x00\x01" * 100, 16000, 1)
        assert not codec.validate_frame(b"\x00", 16000, 1)  # Odd bytes

        # Get frame size
        size = codec.get_frame_size_bytes(16000, 1, 20)  # 20ms
        assert size > 0

        # Encode/decode (PCM16 is passthrough)
        data = b"test-audio"
        encoded = await codec.encode(data)
        assert encoded == data
        decoded = await codec.decode(encoded)
        assert decoded == data


# ============================================================================
# Flow Control Tests
# ============================================================================


class TestFlowControl:
    """Test flow control and packet ordering."""

    @pytest.mark.asyncio
    async def test_sequence_validation(self):
        """Test sequence number validation."""
        controller = FlowController("stream-1")

        # Valid sequence
        result = await controller.validate_sequence(0)
        assert result["valid"]
        assert not result["is_duplicate"]

        # Valid next
        result = await controller.validate_sequence(1)
        assert result["valid"]

        # Duplicate
        result = await controller.validate_sequence(1)
        assert not result["valid"]
        assert result["is_duplicate"]

    @pytest.mark.asyncio
    async def test_missing_packets(self):
        """Test missing packet detection."""
        controller = FlowController("stream-1")

        # Send sequence 0
        await controller.validate_sequence(0)

        # Skip to sequence 5 (missing 1-4)
        result = await controller.validate_sequence(5)
        assert result["missing_count"] == 4

    @pytest.mark.asyncio
    async def test_out_of_order_detection(self):
        """Test out-of-order packet detection."""
        controller = FlowController("stream-1")

        # Send in order
        await controller.validate_sequence(0)
        await controller.validate_sequence(1)

        # Send out of order
        result = await controller.validate_sequence(2)
        await controller.validate_sequence(3)
        result = await controller.validate_sequence(2)  # Already seen
        assert result["is_duplicate"]

    @pytest.mark.asyncio
    async def test_backpressure(self):
        """Test backpressure detection."""
        controller = FlowController("stream-1", backpressure_threshold=0.8)

        # Low utilization
        assert not await controller.check_backpressure(0.5)

        # High utilization - backpressure active
        assert await controller.check_backpressure(0.85)

        # Back to normal - backpressure released
        assert not await controller.check_backpressure(0.5)


# ============================================================================
# Performance Tests
# ============================================================================


class TestPerformance:
    """Test performance optimization."""

    @pytest.mark.asyncio
    async def test_processing_pipeline(self):
        """Test processing pipeline."""
        pipeline = ProcessingPipeline(
            batch_size=32,
            max_concurrent_streams=10,
        )

        # Register stream
        assert await pipeline.register_stream("stream-1")

        # Cannot register duplicate
        assert not await pipeline.register_stream("stream-1")

        # Queue frame
        assert await pipeline.queue_frame("stream-1", b"test-audio")

        # Process batch
        count = await pipeline.process_batch()
        assert count >= 0

        # Unregister
        await pipeline.unregister_stream("stream-1")

    @pytest.mark.asyncio
    async def test_performance_budget(self):
        """Test performance budget constraints."""
        from app.infrastructure.audio import PerformanceBudget, PerformanceMonitor

        budget = PerformanceBudget(
            max_frame_latency_ms=20.0,
            max_concurrent_streams=100,
        )
        monitor = PerformanceMonitor(budget)

        # Good latency
        violation = await monitor.check_frame_latency("stream-1", 15.0)
        assert violation is None

        # Bad latency
        violation = await monitor.check_frame_latency("stream-1", 50.0)
        assert violation is not None


# ============================================================================
# Monitoring Tests
# ============================================================================


class TestMonitoring:
    """Test metrics collection and monitoring."""

    @pytest.mark.asyncio
    async def test_metrics_collection(self):
        """Test metrics collection."""
        collector = AudioMetricsCollector()

        # Record metrics
        await collector.record_frame_latency("stream-1", 15.5)
        await collector.record_frame_latency("stream-1", 16.2)
        await collector.record_buffer_utilization("stream-1", 0.5)
        await collector.record_packet_loss("stream-1", 0.01)

        # Get stream metrics
        metrics = await collector.get_stream_metrics("stream-1")
        assert metrics["stream_id"] == "stream-1"
        assert len(metrics["metrics"]) > 0

    @pytest.mark.asyncio
    async def test_global_metrics(self):
        """Test global metrics aggregation."""
        collector = AudioMetricsCollector()

        # Record stream events
        await collector.record_stream_created()
        await collector.record_stream_created()
        await collector.record_stream_destroyed()

        # Get global metrics
        global_metrics = await collector.get_global_metrics()
        assert global_metrics["current_active_streams"] == 1
        assert global_metrics["peak_concurrent_streams"] == 2
        assert global_metrics["total_streams_created"] == 2

    @pytest.mark.asyncio
    async def test_health_status(self):
        """Test health status."""
        collector = AudioMetricsCollector()

        # Add good metrics
        for i in range(5):
            await collector.record_frame_latency("stream-1", 10.0 + i)
            await collector.record_packet_loss("stream-1", 0.001)

        health = await collector.get_health_status()
        assert "health" in health
        assert health["health"] in ["HEALTHY", "WARNING", "DEGRADED"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
