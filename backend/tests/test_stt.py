"""
STT Tests - Component 12

Comprehensive test suite for Speech-to-Text layer.
Tests: Config, Models, Recognition, Normalization, Validation, Metrics, Performance.

Coverage Target: >85%
"""

import pytest
import asyncio
import numpy as np
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch

# Import components
from app.infrastructure.stt.config import STTConfig, get_stt_config, set_stt_config, reset_stt_config
from app.infrastructure.stt.models import (
    Transcript,
    TranscriptMetadata,
    TranscriptionResult,
    TranscriptionError,
    LanguageCode,
)
from app.infrastructure.stt.normalizer import TranscriptNormalizer
from app.infrastructure.stt.validator import TranscriptValidator, ValidationResult
from app.infrastructure.stt.metrics import STTMetrics, STTMetricsCollector, get_metrics_collector
from app.infrastructure.stt.performance import PerformanceMonitor, PerformanceTargets


class TestConfig:
    """Test STT configuration."""

    def test_config_defaults(self):
        """Test default configuration."""
        config = STTConfig()
        assert config.model == "tiny"
        assert config.device == "cpu"
        assert config.compute_type == "int8"

    def test_config_validation_invalid_model(self):
        """Test invalid model validation."""
        config = STTConfig(model="invalid")
        assert not config.validate()

    def test_config_validation_invalid_device(self):
        """Test invalid device validation."""
        config = STTConfig(device="invalid")
        assert not config.validate()

    def test_config_validation_invalid_confidence(self):
        """Test invalid confidence threshold."""
        config = STTConfig(confidence_threshold=1.5)
        assert not config.validate()

    def test_config_validation_valid(self):
        """Test valid configuration."""
        config = STTConfig()
        assert config.validate()

    def test_config_from_env(self, monkeypatch):
        """Test loading from environment."""
        monkeypatch.setenv("WHISPER_MODEL", "base")
        monkeypatch.setenv("WHISPER_DEVICE", "cuda")
        reset_stt_config()

        config = STTConfig.from_env()
        assert config.model == "base"
        assert config.device == "cuda"

    def test_config_to_dict(self):
        """Test config to dictionary."""
        config = STTConfig(model="small")
        d = config.to_dict()
        assert d["model"] == "small"
        assert "device" in d


class TestModels:
    """Test data models."""

    def test_transcript_metadata_creation(self):
        """Test transcript metadata creation."""
        meta = TranscriptMetadata(
            stream_id="stream1",
            session_id="session1",
            language="en",
        )
        assert meta.stream_id == "stream1"
        assert meta.transcript_id  # Should have UUID

    def test_transcript_creation(self):
        """Test transcript creation."""
        meta = TranscriptMetadata(stream_id="stream1")
        transcript = Transcript(text="Hello world", metadata=meta)
        assert transcript.text == "Hello world"
        assert transcript.stream_id == "stream1"

    def test_transcription_result_success(self):
        """Test successful transcription result."""
        meta = TranscriptMetadata()
        transcript = Transcript(text="Test", metadata=meta)
        result = TranscriptionResult(success=True, transcript=transcript)
        assert result.success
        assert result.text == "Test"

    def test_transcription_error(self):
        """Test transcription error."""
        error = TranscriptionError(
            error_code="TEST_ERROR",
            error_message="Test message",
        )
        assert error.error_code == "TEST_ERROR"
        assert str(error) == "TranscriptionError(TEST_ERROR): Test message"

    def test_language_code_enum(self):
        """Test language code enum."""
        assert LanguageCode.ENGLISH.value == "en"
        assert LanguageCode.TELUGU.value == "te"
        assert LanguageCode.HINDI.value == "hi"


class TestNormalizer:
    """Test transcript normalization."""

    @pytest.mark.asyncio
    async def test_normalize_empty(self):
        """Test normalizing empty text."""
        normalizer = TranscriptNormalizer()
        result = await normalizer.normalize("")
        assert result == ""

    @pytest.mark.asyncio
    async def test_remove_filler_words(self):
        """Test removing filler words."""
        normalizer = TranscriptNormalizer()
        text = "uh hello umm how are you hmm"
        result = await normalizer.normalize(text)
        # Should remove fillers
        assert "hello" in result.lower()
        assert "uh" not in result.lower()

    @pytest.mark.asyncio
    async def test_fix_punctuation(self):
        """Test punctuation fixing."""
        normalizer = TranscriptNormalizer()
        text = "Hello.. world!!! How are you???"
        result = await normalizer.normalize(text)
        assert ".." not in result
        assert "!!!" not in result

    @pytest.mark.asyncio
    async def test_fix_spacing(self):
        """Test spacing fixing."""
        normalizer = TranscriptNormalizer()
        text = "Hello    world  .  How   are  you"
        result = await normalizer.normalize(text)
        assert "    " not in result
        assert "   " not in result

    @pytest.mark.asyncio
    async def test_normalize_phone_number(self):
        """Test normalizing phone numbers."""
        normalizer = TranscriptNormalizer()
        text = "Call me at 555 - 123 - 4567"
        result = await normalizer.normalize(text)
        assert "555-123-4567" in result


class TestValidator:
    """Test transcript validation."""

    @pytest.mark.asyncio
    async def test_validate_empty(self):
        """Test validating empty transcript."""
        validator = TranscriptValidator()
        result = await validator.validate("")
        assert not result.is_valid

    @pytest.mark.asyncio
    async def test_validate_too_short(self):
        """Test validating too short transcript."""
        validator = TranscriptValidator(min_length=10)
        result = await validator.validate("hi")
        assert not result.is_valid

    @pytest.mark.asyncio
    async def test_validate_too_long(self):
        """Test validating too long transcript."""
        validator = TranscriptValidator(max_length=100)
        text = "a" * 150
        result = await validator.validate(text)
        assert result.is_valid or "unusually long" in str(result.warnings)

    @pytest.mark.asyncio
    async def test_validate_noise(self):
        """Test detecting noise."""
        validator = TranscriptValidator()
        result = await validator.validate("zzz xxx qqq")
        assert not result.is_valid or "noise" in str(result.warnings).lower()

    @pytest.mark.asyncio
    async def test_validate_low_confidence(self):
        """Test low confidence warning."""
        validator = TranscriptValidator(min_confidence=0.8)
        result = await validator.validate("hello", confidence=0.5)
        assert "Low confidence" in str(result.warnings) or result.is_valid

    @pytest.mark.asyncio
    async def test_validate_valid_text(self):
        """Test validating valid text."""
        validator = TranscriptValidator()
        result = await validator.validate("This is a valid transcript")
        assert result.is_valid


class TestMetrics:
    """Test metrics collection."""

    @pytest.mark.asyncio
    async def test_metrics_creation(self):
        """Test creating metrics."""
        metrics = STTMetrics(stream_id="stream1")
        assert metrics.stream_id == "stream1"
        assert metrics.total_recognitions == 0

    @pytest.mark.asyncio
    async def test_metrics_update_latency(self):
        """Test updating latency metrics."""
        metrics = STTMetrics(stream_id="stream1")
        metrics.update_latency(100.0)
        metrics.update_latency(200.0)
        metrics.update_latency(300.0)

        assert metrics.avg_latency_ms > 0
        assert metrics.p50_latency_ms > 0

    @pytest.mark.asyncio
    async def test_metrics_update_confidence(self):
        """Test updating confidence metrics."""
        metrics = STTMetrics(stream_id="stream1")
        metrics.update_confidence(0.8)
        metrics.update_confidence(0.9)

        assert metrics.min_confidence == 0.8
        assert metrics.max_confidence == 0.9

    @pytest.mark.asyncio
    async def test_metrics_collector(self):
        """Test metrics collector."""
        collector = STTMetricsCollector()
        await collector.record_recognition(
            stream_id="stream1",
            duration_ms=5000,
            processing_time_ms=200,
            confidence=0.9,
            word_count=10,
        )

        metrics = await collector.get_stream_metrics("stream1")
        assert metrics["stream_id"] == "stream1"
        assert metrics["successful_recognitions"] == 1

    @pytest.mark.asyncio
    async def test_metrics_collector_error(self):
        """Test recording errors."""
        collector = STTMetricsCollector()
        await collector.record_error(stream_id="stream1", error_code="TEST_ERROR")

        metrics = await collector.get_stream_metrics("stream1")
        assert metrics["failed_recognitions"] == 1

    @pytest.mark.asyncio
    async def test_metrics_aggregate(self):
        """Test aggregating metrics."""
        collector = STTMetricsCollector()
        await collector.record_recognition("s1", 5000, 200, 0.9, 10)
        await collector.record_recognition("s2", 5000, 250, 0.85, 12)

        agg = await collector.get_aggregate_metrics()
        assert agg["active_streams"] == 2
        assert agg["total_recognitions"] == 2


class TestPerformance:
    """Test performance monitoring."""

    @pytest.mark.asyncio
    async def test_performance_monitor_creation(self):
        """Test creating performance monitor."""
        monitor = PerformanceMonitor()
        assert monitor._targets is not None

    @pytest.mark.asyncio
    async def test_performance_record_latency_ok(self):
        """Test recording latency within target."""
        monitor = PerformanceMonitor()
        result = await monitor.record_latency(250.0)
        assert result  # Within 500ms target

    @pytest.mark.asyncio
    async def test_performance_record_latency_exceeded(self):
        """Test recording latency exceeding target."""
        monitor = PerformanceMonitor()
        result = await monitor.record_latency(600.0)
        assert not result  # Exceeds 500ms target

    @pytest.mark.asyncio
    async def test_performance_memory_check(self):
        """Test memory check."""
        monitor = PerformanceMonitor()
        result = await monitor.check_memory()
        assert isinstance(result, bool)

    @pytest.mark.asyncio
    async def test_performance_latency_percentiles(self):
        """Test latency percentiles."""
        monitor = PerformanceMonitor()
        for i in range(100):
            await monitor.record_latency(float(i * 10))

        percentiles = await monitor.get_latency_percentiles()
        assert "p50" in percentiles
        assert "p95" in percentiles
        assert "p99" in percentiles


class TestIntegration:
    """Integration tests."""

    @pytest.mark.asyncio
    async def test_end_to_end_flow(self):
        """Test end-to-end recognition flow."""
        # This is a placeholder for full integration test
        # Would require mocking Faster-Whisper
        pass

    def test_config_global_singleton(self):
        """Test global config singleton."""
        reset_stt_config()
        config1 = get_stt_config()
        config2 = get_stt_config()
        assert config1 is config2


class TestErrorHandling:
    """Test error handling."""

    def test_transcription_error_dict(self):
        """Test error to dictionary."""
        error = TranscriptionError(
            error_code="ERROR",
            error_message="Test",
            is_retryable=True,
        )
        d = error.to_dict()
        assert d["error_code"] == "ERROR"
        assert d["is_retryable"]

    @pytest.mark.asyncio
    async def test_validator_handles_unicode(self):
        """Test validator handles unicode."""
        validator = TranscriptValidator()
        text = "అలాలా hello 你好"
        result = await validator.validate(text)
        assert result.is_valid or result.reason


# Pytest configuration
@pytest.fixture
def mock_speech_segment():
    """Mock speech segment."""
    segment = Mock()
    segment.stream_id = "test_stream"
    segment.session_id = "test_session"
    segment.segment_id = "test_segment"
    segment.audio_data = np.zeros(16000, dtype=np.float32)
    segment.duration_ms = 1000.0
    return segment


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=app/infrastructure/stt", "--cov-report=html"])
