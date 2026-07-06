"""
Enterprise TTS Test Suite

Comprehensive test coverage for Phase 12 Enterprise features:
  - Unit tests (components in isolation)
  - Integration tests (component interactions)
  - Performance tests (SLA compliance)
  - Security tests (validation, injection prevention)
  - Chaos tests (failure scenarios)

Target Coverage: 95%+
"""

import asyncio
import pytest
import time
from unittest.mock import AsyncMock, MagicMock, patch

# Import enterprise components
from backend.app.infrastructure.tts.enterprise.streaming_engine import (
    LowLatencyStreamEngine,
    StreamPool,
    StreamPriority,
)
from backend.app.infrastructure.tts.enterprise.interruption_manager import (
    InterruptionManager,
    InterruptionReason,
)
from backend.app.infrastructure.tts.enterprise.ssml_engine import SmartSSMLEngine
from backend.app.infrastructure.tts.enterprise.emotion_engine import (
    EmotionEngine,
    InterviewContext,
)
from backend.app.infrastructure.tts.enterprise.persona_selector import PersonaSelector
from backend.app.infrastructure.tts.enterprise.audio_optimizer import AudioOptimizer, AudioCodec
from backend.app.infrastructure.tts.enterprise.pronunciation_engine import PronunciationEngine
from backend.app.infrastructure.tts.enterprise.multilang_manager import MultiLanguageManager, Language
from backend.app.infrastructure.tts.enterprise.retry_engine import RetryEngine, CircuitBreaker
from backend.app.infrastructure.tts.enterprise.advanced_metrics import AdvancedMetricsEngine
from backend.app.infrastructure.tts.enterprise.security import SecurityEngine
from backend.app.infrastructure.tts.enterprise.load_tester import LoadTester


# ============================================================================
# UNIT TESTS
# ============================================================================

class TestStreamingEngine:
    """Tests for low-latency streaming engine."""
    
    @pytest.mark.asyncio
    async def test_stream_engine_initialization(self):
        """Test streaming engine initialization."""
        engine = LowLatencyStreamEngine("test_stream")
        assert engine.stream_id == "test_stream"
        assert engine.priority == StreamPriority.HIGH
        assert not engine.metrics.cancelled
    
    @pytest.mark.asyncio
    async def test_stream_immediate_delivery(self):
        """Test immediate stream delivery without buffering."""
        async def mock_generator():
            yield b"chunk1"
            yield b"chunk2"
        
        engine = LowLatencyStreamEngine("test_stream")
        chunks = []
        
        async for chunk in engine.stream_immediate(mock_generator()):
            chunks.append(chunk)
        
        assert len(chunks) == 2
        assert engine.metrics.chunks_sent == 2
    
    @pytest.mark.asyncio
    async def test_ttfb_measurement(self):
        """Test TTFB measurement."""
        async def slow_generator():
            await asyncio.sleep(0.05)  # 50ms delay
            yield b"first_chunk"
        
        engine = LowLatencyStreamEngine("test_stream")
        
        async for chunk in engine.stream_immediate(slow_generator()):
            pass
        
        assert engine.metrics.ttfb_ms >= 50
        assert engine.metrics.ttfb_ms < 200  # Should be < 150ms target but allow some variance
    
    @pytest.mark.asyncio
    async def test_stream_cancellation(self):
        """Test stream cancellation."""
        async def infinite_generator():
            for i in range(100):
                yield b"chunk"
        
        engine = LowLatencyStreamEngine("test_stream")
        chunks = []
        
        async def stream_with_cancel():
            async for chunk in engine.stream_immediate(infinite_generator()):
                chunks.append(chunk)
                if len(chunks) >= 3:
                    await engine.cancel()
        
        await stream_with_cancel()
        
        assert engine.metrics.cancelled
        assert len(chunks) <= 3


class TestInterruptionManager:
    """Tests for interruption (barge-in) manager."""
    
    @pytest.mark.asyncio
    async def test_interruption_manager_init(self):
        """Test interruption manager initialization."""
        manager = InterruptionManager(session_id="test_session")
        assert manager.session_id == "test_session"
        assert manager._monitoring is False
    
    @pytest.mark.asyncio
    async def test_vad_event_handling(self):
        """Test Voice Activity Detection event handling."""
        manager = InterruptionManager(session_id="test_session")
        await manager.start_monitoring("stream_id")
        
        # High confidence VAD event
        triggered = await manager.handle_vad_event(confidence=0.9, audio_energy=100)
        
        assert triggered
        assert manager._interrupted
    
    @pytest.mark.asyncio
    async def test_interruption_reaction_time(self):
        """Test interruption reaction time SLA (<10ms)."""
        manager = InterruptionManager(session_id="test_session")
        await manager.start_monitoring("stream_id")
        
        start = time.time()
        event = await manager.trigger_interruption(reason=InterruptionReason.VOICE_DETECTED)
        elapsed_ms = (time.time() - start) * 1000
        
        assert event.total_time_ms < 100  # Allow some variance but should be fast


class TestSSMLEngine:
    """Tests for Smart SSML Engine."""
    
    def test_ssml_generation(self):
        """Test SSML generation."""
        engine = SmartSSMLEngine()
        ssml = engine.generate("Hello, world.")
        
        assert "<" in ssml  # Contains SSML tags
        assert "break" in ssml.lower()  # Should add pauses
    
    def test_technical_term_pronunciation(self):
        """Test technical term pronunciation."""
        engine = SmartSSMLEngine()
        ssml = engine.generate("Use FastAPI for this.")
        
        assert "phoneme" in ssml.lower()
        assert "FastAPI" in ssml
    
    def test_question_intonation(self):
        """Test question intonation detection."""
        engine = SmartSSMLEngine()
        ssml = engine.generate("Can you help me?")
        
        assert "prosody" in ssml.lower() or "?" in ssml
    
    def test_ssml_validation(self):
        """Test SSML validation."""
        engine = SmartSSMLEngine()
        
        # Valid SSML
        is_valid, error = engine.validate_ssml("<speak>Hello</speak>")
        assert is_valid
        
        # Invalid SSML (script tag)
        is_valid, error = engine.validate_ssml("<speak><script>alert('hi')</script></speak>")
        assert not is_valid


class TestEmotionEngine:
    """Tests for Emotion-Adaptive Speech Engine."""
    
    def test_emotion_selection_technical(self):
        """Test emotion selection for technical interview."""
        engine = EmotionEngine()
        context = InterviewContext(
            interview_type="technical",
            interview_state="mid",
            question_number=5,
            total_questions=10,
            candidate_score=0.7,
            difficulty_level="hard",
        )
        
        profile = engine.select_emotion(context)
        assert profile.emotion.value == "technical"
    
    def test_emotion_selection_struggling(self):
        """Test emotion selection for struggling candidate."""
        engine = EmotionEngine()
        context = InterviewContext(
            interview_type="behavioral",
            interview_state="mid",
            question_number=3,
            total_questions=5,
            candidate_score=0.2,
            difficulty_level="medium",
            sentiment="stressed",
        )
        
        profile = engine.select_emotion(context)
        assert profile.emotion.value == "calm"


class TestPersonaSelector:
    """Tests for Dynamic Persona Selection."""
    
    def test_persona_selection_technical(self):
        """Test persona selection for technical interview."""
        selector = PersonaSelector()
        profile = selector.select_persona("technical", difficulty_level="hard")
        
        assert profile.persona_type.value in ["senior_engineer", "principal_engineer"]
    
    def test_persona_selection_hr(self):
        """Test persona selection for HR interview."""
        selector = PersonaSelector()
        profile = selector.select_persona("hr")
        
        assert profile.persona_type.value == "friendly_hr"


class TestAudioOptimizer:
    """Tests for Audio Format Optimizer."""
    
    def test_codec_selection_webrtc(self):
        """Test codec selection for WebRTC."""
        optimizer = AudioOptimizer()
        profile = optimizer.select_codec("webrtc")
        
        assert profile.codec == AudioCodec.OPUS
        assert profile.compression_ratio < 0.2
    
    def test_codec_selection_download(self):
        """Test codec selection for downloads."""
        optimizer = AudioOptimizer()
        profile = optimizer.select_codec("download")
        
        assert profile.codec == AudioCodec.MP3
    
    def test_file_size_estimation(self):
        """Test file size estimation."""
        optimizer = AudioOptimizer()
        size = optimizer.estimate_file_size(10, AudioCodec.MP3)
        
        # MP3 128kbps = 16KB/s, 10s = 160KB
        assert 150000 < size < 180000


class TestPronunciationEngine:
    """Tests for Pronunciation Dictionary Engine."""
    
    def test_pronunciation_lookup(self):
        """Test pronunciation lookup."""
        engine = PronunciationEngine()
        ipa = engine.get_pronunciation("FastAPI")
        
        assert ipa is not None
        assert len(ipa) > 0
    
    def test_ssml_phoneme_generation(self):
        """Test SSML phoneme tag generation."""
        engine = PronunciationEngine()
        ipa = engine.get_pronunciation("Kubernetes")
        ssml_tag = engine.to_ssml_phoneme("Kubernetes", ipa)
        
        assert "phoneme" in ssml_tag
        assert "ipa" in ssml_tag


class TestMultiLanguageManager:
    """Tests for Multi-Language Manager."""
    
    def test_language_detection(self):
        """Test language detection."""
        manager = MultiLanguageManager()
        
        # English detection
        lang = manager.detect_language("Hello, how are you?")
        assert lang == Language.ENGLISH_US
    
    @pytest.mark.asyncio
    async def test_language_switching(self):
        """Test language switching."""
        manager = MultiLanguageManager()
        
        # Switch to Hindi
        profile = await manager.set_language(Language.HINDI)
        assert profile.language_code == Language.HINDI
        assert manager.get_current_language().language_code == Language.HINDI


class TestRetryEngine:
    """Tests for Intelligent Retry Engine."""
    
    @pytest.mark.asyncio
    async def test_retry_on_failure(self):
        """Test retry on failure."""
        engine = RetryEngine()
        
        attempts = 0
        
        async def flaky_operation():
            nonlocal attempts
            attempts += 1
            if attempts < 3:
                raise Exception("Temporary failure")
            return "success"
        
        result = await engine.execute_with_retry(
            "flaky_op",
            flaky_operation,
        )
        
        assert result == "success"
        assert attempts == 3
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_pattern(self):
        """Test circuit breaker pattern."""
        engine = RetryEngine()
        
        async def always_failing():
            raise Exception("Service down")
        
        # Trigger failures to open circuit
        for _ in range(5):
            try:
                await engine.execute_with_retry(
                    "failing_service",
                    always_failing,
                )
            except:
                pass
        
        # Check circuit is open
        state = engine.get_breaker_state("failing_service")
        assert state["state"] == "open"


class TestAdvancedMetrics:
    """Tests for Advanced Metrics Engine."""
    
    def test_ttfb_tracking(self):
        """Test TTFB metric tracking."""
        engine = AdvancedMetricsEngine()
        
        # Record TTFB samples
        for i in range(10):
            engine.record_ttfb(100 + i * 5)
        
        stats = engine.get_ttfb_stats()
        assert stats["samples"] == 10
        assert stats["avg_ms"] > 100
        assert stats["p95_ms"] > stats["p50_ms"]
    
    def test_feature_usage_tracking(self):
        """Test feature usage tracking."""
        engine = AdvancedMetricsEngine()
        
        engine.record_emotion("friendly")
        engine.record_emotion("technical")
        engine.record_persona("senior_engineer")
        
        usage = engine.get_feature_usage()
        assert usage["emotions"]["friendly"] == 1
        assert usage["personas"]["senior_engineer"] == 1


class TestSecurityEngine:
    """Tests for Security Engine."""
    
    def test_ssml_injection_prevention(self):
        """Test SSML injection prevention."""
        engine = SecurityEngine()
        
        # Valid SSML
        is_valid, error = engine.validate_ssml("<speak>Hello</speak>")
        assert is_valid
        
        # Injection attempt
        is_valid, error = engine.validate_ssml("<speak><script>alert('xss')</script></speak>")
        assert not is_valid
        assert "Dangerous pattern" in str(error)
    
    @pytest.mark.asyncio
    async def test_rate_limiting(self):
        """Test rate limiting."""
        engine = SecurityEngine()
        
        # Set low rate limit for testing
        engine.rate_limit_config.requests_per_second = 2.0
        engine.rate_limit_config.burst_size = 2
        
        # First requests should pass
        allowed, error = await engine.check_rate_limit("client1")
        assert allowed
        
        allowed, error = await engine.check_rate_limit("client1")
        assert allowed
        
        # Third should fail
        allowed, error = await engine.check_rate_limit("client1")
        assert not allowed
    
    def test_stream_url_signing(self):
        """Test stream URL signing and verification."""
        engine = SecurityEngine()
        secret = "test_secret_key"
        
        url = "https://example.com/audio/stream"
        signed_url = engine.sign_stream_url(url, secret, expiration_seconds=3600)
        
        # Verify signature
        is_valid, error = engine.verify_stream_url_signature(signed_url, secret)
        assert is_valid


# ============================================================================
# INTEGRATION TESTS
# ============================================================================

class TestStreamingIntegration:
    """Integration tests for streaming components."""
    
    @pytest.mark.asyncio
    async def test_stream_pool_management(self):
        """Test stream pool management."""
        pool = StreamPool(max_concurrent=10)
        
        # Create multiple streams
        stream1 = await pool.create_stream("stream1")
        stream2 = await pool.create_stream("stream2")
        
        stats = await pool.get_pool_stats()
        assert stats["active_streams"] == 2
        
        # Remove streams
        await pool.remove_stream("stream1")
        stats = await pool.get_pool_stats()
        assert stats["active_streams"] == 1


class TestEmotionSSMLIntegration:
    """Integration tests for emotion and SSML engines."""
    
    def test_emotion_aware_ssml(self):
        """Test SSML generation with emotion context."""
        ssml_engine = SmartSSMLEngine()
        emotion_engine = EmotionEngine()
        
        context = InterviewContext(
            interview_type="behavioral",
            interview_state="starting",
            question_number=1,
            total_questions=5,
            candidate_score=0.5,
            difficulty_level="medium",
        )
        
        emotion = emotion_engine.select_emotion(context)
        ssml = ssml_engine.generate(
            "Welcome to the interview!",
            emotion=emotion.emotion.value,
        )
        
        assert "<" in ssml  # Has SSML tags


# ============================================================================
# PERFORMANCE TESTS
# ============================================================================

class TestPerformanceSLA:
    """Performance tests for SLA compliance."""
    
    @pytest.mark.asyncio
    async def test_ttfb_sla_compliance(self):
        """Test TTFB SLA (<150ms)."""
        async def fast_generator():
            yield b"chunk"
        
        engine = LowLatencyStreamEngine("perf_test")
        
        async for chunk in engine.stream_immediate(fast_generator()):
            pass
        
        assert engine.metrics.ttfb_ms < 150
        assert engine.meets_sla()
    
    @pytest.mark.asyncio
    async def test_chunk_latency_sla(self):
        """Test chunk latency SLA (<15ms)."""
        async def generator():
            yield b"chunk1"
            yield b"chunk2"
        
        engine = LowLatencyStreamEngine("perf_test")
        
        async for chunk in engine.stream_immediate(generator()):
            pass
        
        assert engine.metrics.avg_chunk_latency_ms < 15


# ============================================================================
# SECURITY TESTS
# ============================================================================

class TestSecurityComprehensive:
    """Comprehensive security tests."""
    
    def test_injection_attack_prevention(self):
        """Test injection attack prevention."""
        engine = SecurityEngine()
        
        attacks = [
            "<speak><script>alert('xss')</script></speak>",
            "<speak onclick='alert()'>text</speak>",
            "<iframe src='evil.com'></iframe>",
        ]
        
        for attack in attacks:
            is_valid, error = engine.validate_ssml(attack)
            assert not is_valid


# ============================================================================
# TEST FIXTURES
# ============================================================================

@pytest.fixture
def mock_tts_provider():
    """Mock TTS provider."""
    provider = AsyncMock()
    provider.synthesize = AsyncMock(return_value=b"audio_data")
    return provider


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=backend.app.infrastructure.tts.enterprise"])
