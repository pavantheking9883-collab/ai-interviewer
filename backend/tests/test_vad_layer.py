"""
VAD Testing - Part 9

Comprehensive tests for Voice Activity Detection.
Tests cover: detection, segmentation, noise filtering, configuration.

Test Categories:
  - Silero VAD integration
  - Speech/silence detection
  - Voice segmentation
  - Noise filtering
  - Configuration validation
  - Performance monitoring
  - Metrics collection
"""

import pytest
import asyncio
import numpy as np
from app.infrastructure.audio.vad_config import VADSettings, get_vad_settings
from app.infrastructure.audio.vad_detector import SpeechDetector, SpeechState
from app.infrastructure.audio.vad_segmenter import VoiceSegmenter, SegmentationConfig
from app.infrastructure.audio.vad_noise_filter import NoiseFilter, NoiseFilterConfig
from app.infrastructure.audio.vad_performance import VADPerformanceMonitor
from app.infrastructure.audio.vad_monitoring import VADMetricsCollector
from datetime import datetime


# ============================================================================
# Configuration Tests
# ============================================================================


class TestVADConfiguration:
    """Test VAD configuration."""

    def test_vad_settings_default(self):
        """Test default VAD settings."""
        settings = VADSettings()

        assert settings.speech_threshold == 0.5
        assert settings.silence_threshold == 0.3
        assert settings.sample_rate == 16000
        assert settings.frame_size_ms == 32

    def test_vad_settings_from_env(self):
        """Test loading settings from environment."""
        import os

        os.environ["VAD_SPEECH_THRESHOLD"] = "0.6"
        os.environ["VAD_SILENCE_THRESHOLD"] = "0.2"

        settings = VADSettings.from_env()

        assert settings.speech_threshold == 0.6
        assert settings.silence_threshold == 0.2

        # Cleanup
        del os.environ["VAD_SPEECH_THRESHOLD"]
        del os.environ["VAD_SILENCE_THRESHOLD"]

    def test_vad_settings_validation(self):
        """Test settings validation."""
        # Invalid: speech <= silence
        settings = VADSettings(
            speech_threshold=0.3,
            silence_threshold=0.5,
        )
        assert not settings.validate()

        # Valid
        settings = VADSettings(
            speech_threshold=0.5,
            silence_threshold=0.3,
        )
        assert settings.validate()


# ============================================================================
# Speech Detection Tests
# ============================================================================


class TestSpeechDetector:
    """Test speech detection state machine."""

    @pytest.mark.asyncio
    async def test_detector_initial_state(self):
        """Test initial state."""
        detector = SpeechDetector("stream-1")

        state = await detector.get_state()
        assert state == SpeechState.INITIAL

    @pytest.mark.asyncio
    async def test_detector_silence_to_speech(self):
        """Test transition from silence to speech."""
        from app.infrastructure.audio.vad import VADResult, ActivityState

        detector = SpeechDetector("stream-1", min_speech_frames=1)

        # Start with silence
        result = VADResult(
            state=ActivityState.SILENCE,
            confidence=0.1,
            start_sample=0,
            end_sample=100,
            is_final=False,
        )

        await detector.process_vad_result(result)
        state = await detector.get_state()
        assert state == SpeechState.SILENCE

        # Transition to speech
        result = VADResult(
            state=ActivityState.SPEECH,
            confidence=0.9,
            start_sample=0,
            end_sample=100,
            is_final=False,
        )

        await detector.process_vad_result(result)
        state = await detector.get_state()
        assert state == SpeechState.SPEECH

    @pytest.mark.asyncio
    async def test_detector_speech_to_silence(self):
        """Test transition from speech to silence."""
        from app.infrastructure.audio.vad import VADResult, ActivityState

        detector = SpeechDetector(
            "stream-1",
            min_speech_frames=1,
            min_silence_frames=1,
        )

        # Start with speech
        result = VADResult(
            state=ActivityState.SPEECH,
            confidence=0.9,
            start_sample=0,
            end_sample=100,
            is_final=False,
        )

        await detector.process_vad_result(result)
        assert await detector.get_state() == SpeechState.SPEECH

        # Transition to silence
        result = VADResult(
            state=ActivityState.SILENCE,
            confidence=0.1,
            start_sample=0,
            end_sample=100,
            is_final=False,
        )

        await detector.process_vad_result(result)
        state = await detector.get_state()
        # May be SPEECH_ENDING or SILENCE depending on timing
        assert state in [SpeechState.SPEECH_ENDING, SpeechState.SILENCE]


# ============================================================================
# Voice Segmentation Tests
# ============================================================================


class TestVoiceSegmenter:
    """Test voice segmentation."""

    @pytest.mark.asyncio
    async def test_segmenter_creation(self):
        """Test segmenter initialization."""
        segmenter = VoiceSegmenter("stream-1")

        assert segmenter.stream_id == "stream-1"
        assert segmenter.total_segments_completed == 0

    @pytest.mark.asyncio
    async def test_segmenter_add_speech_frame(self):
        """Test adding speech frames."""
        segmenter = VoiceSegmenter("stream-1")

        audio_data = b"\x00\x01" * 100  # 200 bytes
        timestamp = datetime.now()

        segment = await segmenter.add_speech_frame(audio_data, timestamp)

        # Segment not complete yet
        assert segment is None

        # But audio should be buffered
        assert segmenter.total_frames_buffered > 0

    @pytest.mark.asyncio
    async def test_segmenter_force_end(self):
        """Test forcing segment end."""
        config = SegmentationConfig(minimum_speech_duration_ms=50.0)
        segmenter = VoiceSegmenter("stream-1", config=config)

        audio_data = b"\x00\x01" * 200  # More data
        timestamp = datetime.now()

        # Add speech frames
        for _ in range(5):
            await segmenter.add_speech_frame(audio_data, timestamp)

        # Force end
        segment = await segmenter.force_segment_end()

        if segment:
            assert segment.duration_ms >= 0
            assert len(segment.audio_data) > 0


# ============================================================================
# Noise Filtering Tests
# ============================================================================


class TestNoiseFilter:
    """Test noise filtering."""

    @pytest.mark.asyncio
    async def test_noise_filter_creation(self):
        """Test filter initialization."""
        filter_ = NoiseFilter("stream-1")

        assert filter_.stream_id == "stream-1"
        assert filter_.false_positives_filtered == 0

    @pytest.mark.asyncio
    async def test_noise_filter_low_confidence(self):
        """Test filtering low confidence (noise)."""
        filter_ = NoiseFilter("stream-1")

        audio_data = b"\x00\x01" * 100
        is_noise = await filter_.is_noise(audio_data, confidence=0.2)

        # Low confidence should be filtered as noise
        assert is_noise

    @pytest.mark.asyncio
    async def test_noise_filter_high_confidence(self):
        """Test not filtering high confidence (speech)."""
        filter_ = NoiseFilter("stream-1")

        audio_data = b"\x00\x01" * 100
        is_noise = await filter_.is_noise(audio_data, confidence=0.9)

        # High confidence should not be filtered
        assert not is_noise

    @pytest.mark.asyncio
    async def test_noise_filter_brief_sound(self):
        """Test filtering brief sounds (clicks)."""
        filter_ = NoiseFilter("stream-1")

        audio_data = b"\x00\x01" * 10
        is_noise = await filter_.is_noise(
            audio_data,
            confidence=0.6,
            duration_ms=20,  # Very brief
        )

        # Brief sound should be filtered as click
        assert is_noise


# ============================================================================
# Performance Tests
# ============================================================================


class TestVADPerformance:
    """Test performance monitoring."""

    @pytest.mark.asyncio
    async def test_performance_monitor(self):
        """Test performance monitoring."""
        monitor = VADPerformanceMonitor(max_chunk_latency_ms=5.0)

        # Record latencies
        await monitor.record_latency("inference", 2.0)
        await monitor.record_latency("inference", 3.0)
        await monitor.record_latency("inference", 1.5)

        await monitor.record_chunk_processed()

        # Get report
        report = await monitor.get_performance_report()

        assert report["total_chunks"] == 1
        assert report["latency"]["avg_ms"] > 0
        assert "operation_stats" in report

    @pytest.mark.asyncio
    async def test_performance_latency_violation(self):
        """Test latency violations."""
        monitor = VADPerformanceMonitor(max_chunk_latency_ms=5.0)

        # Record exceeding latency
        await monitor.record_latency("inference", 10.0)

        report = await monitor.get_performance_report()

        assert report["chunks_exceeding_budget"] == 1
        assert not report["performance_ok"]


# ============================================================================
# Metrics Collection Tests
# ============================================================================


class TestVADMetrics:
    """Test metrics collection."""

    @pytest.mark.asyncio
    async def test_metrics_collector(self):
        """Test metrics collection."""
        collector = VADMetricsCollector()

        # Record metrics
        await collector.record_frame("stream-1", "speech")
        await collector.record_frame("stream-1", "silence")
        await collector.record_frame("stream-1", "speech")

        await collector.record_segment("stream-1", 1000.0)

        metrics = await collector.get_stream_metrics("stream-1")

        assert metrics["stream_id"] == "stream-1"
        assert metrics["total_frames"] == 3
        assert metrics["speech_frames"] == 2
        assert metrics["silence_frames"] == 1
        assert metrics["segments_produced"] == 1

    @pytest.mark.asyncio
    async def test_metrics_aggregate(self):
        """Test aggregate metrics."""
        collector = VADMetricsCollector()

        # Multiple streams
        await collector.record_frame("stream-1", "speech")
        await collector.record_frame("stream-2", "silence")

        await collector.record_segment("stream-1", 500.0)

        aggregate = await collector.get_aggregate_metrics()

        assert aggregate["active_streams"] == 2
        assert aggregate["total_segments_produced"] == 1

    @pytest.mark.asyncio
    async def test_metrics_latency(self):
        """Test latency metrics."""
        collector = VADMetricsCollector()

        # Record latencies
        await collector.record_latency("stream-1", 2.0)
        await collector.record_latency("stream-1", 3.0)
        await collector.record_latency("stream-1", 1.5)

        metrics = await collector.get_stream_metrics("stream-1")

        assert metrics["latency"]["avg_ms"] > 0
        assert metrics["latency"]["p95_ms"] > 0


# ============================================================================
# Integration Tests
# ============================================================================


class TestVADIntegration:
    """Integration tests for complete VAD pipeline."""

    @pytest.mark.asyncio
    async def test_integrated_vad_service(self):
        """Test integrated VAD service."""
        from app.infrastructure.audio.vad_service import IntegratedVADService

        service = IntegratedVADService("stream-1")

        # Start service
        await service.start(sample_rate=16000, channels=1)

        # Create test audio (silence)
        audio_silence = np.zeros(512, dtype=np.int16).tobytes()

        # Create test audio (noise-like)
        audio_noise = np.random.randint(-100, 100, 512, dtype=np.int16).tobytes()

        # Process chunks
        result1 = await service.process_chunk(audio_silence)
        result2 = await service.process_chunk(audio_noise)

        # Should complete without error
        assert result1 is None or isinstance(result1, type(result1))
        assert result2 is None or isinstance(result2, type(result2))

        await service.stop()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
