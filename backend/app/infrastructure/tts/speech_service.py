"""
Speech Service - Component 5

Main TTS API integrating all components.
This is the primary interface for Phase 11 to convert text to speech.

Methods:
  - initialize(): Initialize TTS service
  - shutdown(): Shutdown TTS service
  - synthesize(): Synthesize speech (non-streaming)
  - stream(): Synthesize and stream speech
  - cancel(): Cancel active synthesis
  - health(): Get health status

Input: InterviewResponse from Phase 11
Output: SpeechResponse with audio data
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import AsyncGenerator, Optional

from .audio_cache import AudioCache, get_audio_cache
from .audio_streamer import AudioStreamer, get_stream_manager
from .config import TTSConfig, get_tts_config
from .edge_tts_provider import EdgeTTSProvider
from .events import TTSEventBus, get_event_bus
from .exceptions import SynthesisError, TTSException
from .metrics import TTSMetricsCollector, get_metrics_collector
from .models import (
    AudioChunk,
    AudioFormat,
    AudioMetadata,
    SpeechRequest,
    SpeechResponse,
    SpeechState,
    TTSHealth,
)
from .performance import TTSPerformanceMonitor, get_performance_monitor
from .voice_manager import VoiceManager, get_voice_manager
from .voice_persona import PersonaType, VoicePersonaManager, get_persona_manager

# Import enterprise components
try:
    from .enterprise.streaming_engine import get_stream_pool
    from .enterprise.interruption_manager import get_interruption_registry
    from .enterprise.ssml_engine import get_ssml_engine
    from .enterprise.emotion_engine import get_emotion_engine
    from .enterprise.persona_selector import get_persona_selector
    from .enterprise.pregenerator import get_pregenerator_manager
    from .enterprise.redis_cache import get_multi_tier_cache
    from .enterprise.audio_optimizer import get_audio_optimizer
    from .enterprise.pronunciation_engine import get_pronunciation_engine
    from .enterprise.multilang_manager import get_multilang_manager
    from .enterprise.timestamp_generator import get_timestamp_generator
    from .enterprise.thinking_audio import get_thinking_audio_generator
    from .enterprise.retry_engine import get_retry_engine
    from .enterprise.advanced_metrics import get_advanced_metrics_engine
    from .enterprise.observability import get_observability_engine
    from .enterprise.security import get_security_engine
    ENTERPRISE_ENABLED = True
except ImportError:
    ENTERPRISE_ENABLED = False
    logger_setup = logging.getLogger(__name__)
    logger_setup.warning("Enterprise components not available - running in standard mode")

logger = logging.getLogger(__name__)


class SpeechService:
    """
    Main TTS service.
    
    Integrates all TTS components to provide speech synthesis.
    Primary interface for Phase 11 Interview Orchestration.
    """

    def __init__(self, config: Optional[TTSConfig] = None):
        """
        Initialize speech service.
        
        Args:
            config: TTS configuration
        """
        self.config = config or get_tts_config()
        
        # Core components
        self.voice_manager = get_voice_manager()
        self.provider = EdgeTTSProvider(self.config)
        self.cache = get_audio_cache()
        self.stream_manager = get_stream_manager()
        self.persona_manager = get_persona_manager()
        
        # Monitoring
        self.metrics = get_metrics_collector()
        self.performance = get_performance_monitor()
        self.events = get_event_bus()
        
        # Enterprise components (optional)
        self.enterprise_enabled = ENTERPRISE_ENABLED
        if ENTERPRISE_ENABLED:
            self.stream_pool = get_stream_pool()
            self.interruption_registry = get_interruption_registry()
            self.ssml_engine = get_ssml_engine()
            self.emotion_engine = get_emotion_engine()
            self.persona_selector = get_persona_selector()
            self.pregenerator = get_pregenerator_manager()
            self.multi_tier_cache = get_multi_tier_cache()
            self.audio_optimizer = get_audio_optimizer()
            self.pronunciation_engine = get_pronunciation_engine()
            self.multilang_manager = get_multilang_manager()
            self.timestamp_generator = get_timestamp_generator()
            self.thinking_audio_gen = get_thinking_audio_generator()
            self.retry_engine = get_retry_engine()
            self.advanced_metrics = get_advanced_metrics_engine()
            self.observability = get_observability_engine()
            self.security = get_security_engine()
        
        # State
        self._initialized = False
        self._active_requests: dict[str, asyncio.Task] = {}
        self._lock = asyncio.Lock()

    async def initialize(self) -> None:
        """Initialize TTS service and all components."""
        if self._initialized:
            logger.warning("SpeechService already initialized")
            return

        logger.info("Initializing SpeechService...")

        # Initialize components
        await self.voice_manager.initialize()
        await self.cache.start()

        self._initialized = True
        logger.info(
            f"SpeechService initialized: "
            f"{self.voice_manager.get_voice_count()} voices loaded, "
            f"cache {'enabled' if self.config.CACHE_ENABLED else 'disabled'}"
        )

    async def shutdown(self) -> None:
        """Shutdown TTS service and cleanup resources."""
        if not self._initialized:
            return

        logger.info("Shutting down SpeechService...")

        # Cancel active requests
        async with self._lock:
            for request_id, task in self._active_requests.items():
                task.cancel()
                logger.info(f"Cancelled active request: {request_id}")

            self._active_requests.clear()

        # Shutdown components
        await self.cache.stop()

        self._initialized = False
        logger.info("SpeechService shutdown complete")

    async def synthesize(self, request: SpeechRequest) -> SpeechResponse:
        """
        Synthesize speech from text (non-streaming).
        
        Args:
            request: Speech synthesis request
        
        Returns:
            SpeechResponse with complete audio data
        
        Raises:
            TTSException: If synthesis fails
        """
        if not self._initialized:
            await self.initialize()

        start_time = time.time()
        await self.metrics.record_request_start(request.session_id)

        try:
            # Check cache first
            if request.cache_enabled and self.config.CACHE_ENABLED:
                cached_audio = await self.cache.get(
                    text=request.text,
                    voice_name=request.voice_name or self.config.VOICE_NAME,
                    rate=request.rate or self.config.SPEECH_RATE,
                    pitch=request.pitch or self.config.SPEECH_PITCH,
                    volume=request.volume or self.config.SPEECH_VOLUME,
                )

                if cached_audio:
                    await self.metrics.record_cache_hit(request.session_id)
                    
                    # Build response from cache
                    generation_time_ms = (time.time() - start_time) * 1000
                    
                    metadata = AudioMetadata(
                        format=AudioFormat.MP3,
                        size_bytes=len(cached_audio),
                        text_length=len(request.text),
                        voice_name=request.voice_name or self.config.VOICE_NAME,
                        cached=True,
                        generation_time_ms=generation_time_ms,
                    )

                    await self.metrics.record_request_success(
                        session_id=request.session_id,
                        first_audio_latency_ms=generation_time_ms,
                        total_generation_ms=generation_time_ms,
                        characters=len(request.text),
                        audio_duration_seconds=0.0,  # Would need to parse audio for actual duration
                        audio_size_bytes=len(cached_audio),
                        cached=True,
                    )

                    await self.events.speech_completed(
                        session_id=request.session_id,
                        request_id=request.request_id,
                        audio_duration_seconds=0.0,
                        audio_size_bytes=len(cached_audio),
                        generation_time_ms=generation_time_ms,
                        cached=True,
                    )

                    return SpeechResponse(
                        request_id=request.request_id,
                        session_id=request.session_id,
                        audio_data=cached_audio,
                        metadata=metadata,
                        state=SpeechState.COMPLETED,
                    )

            await self.metrics.record_cache_miss(request.session_id)

            # Publish start event
            await self.events.speech_started(
                session_id=request.session_id,
                request_id=request.request_id,
                text=request.text,
                voice_name=request.voice_name or self.config.VOICE_NAME,
            )

            # Synthesize audio
            first_audio_time = time.time()
            
            audio_data = await self.provider.synthesize(
                text=request.text,
                voice_name=request.voice_name or self.config.VOICE_NAME,
                rate=request.rate,
                pitch=request.pitch,
                volume=request.volume,
                style=request.style,
                use_ssml=request.use_ssml,
            )

            first_audio_latency_ms = (time.time() - first_audio_time) * 1000
            total_generation_ms = (time.time() - start_time) * 1000

            # Record performance
            await self.performance.record_first_audio_latency(first_audio_latency_ms)

            # Cache the result
            if request.cache_enabled and self.config.CACHE_ENABLED:
                await self.cache.put(
                    text=request.text,
                    voice_name=request.voice_name or self.config.VOICE_NAME,
                    rate=request.rate or self.config.SPEECH_RATE,
                    pitch=request.pitch or self.config.SPEECH_PITCH,
                    volume=request.volume or self.config.SPEECH_VOLUME,
                    audio_data=audio_data,
                    audio_format=AudioFormat.MP3,
                )

            # Build response
            metadata = AudioMetadata(
                format=AudioFormat.MP3,
                size_bytes=len(audio_data),
                text_length=len(request.text),
                voice_name=request.voice_name or self.config.VOICE_NAME,
                cached=False,
                generation_time_ms=total_generation_ms,
            )

            # Record metrics
            await self.metrics.record_request_success(
                session_id=request.session_id,
                first_audio_latency_ms=first_audio_latency_ms,
                total_generation_ms=total_generation_ms,
                characters=len(request.text),
                audio_duration_seconds=0.0,
                audio_size_bytes=len(audio_data),
                cached=False,
            )

            # Publish completion event
            await self.events.speech_completed(
                session_id=request.session_id,
                request_id=request.request_id,
                audio_duration_seconds=0.0,
                audio_size_bytes=len(audio_data),
                generation_time_ms=total_generation_ms,
                cached=False,
            )

            logger.info(
                f"Synthesis complete for {request.request_id}: "
                f"{len(audio_data)} bytes in {total_generation_ms:.1f}ms"
            )

            return SpeechResponse(
                request_id=request.request_id,
                session_id=request.session_id,
                audio_data=audio_data,
                metadata=metadata,
                state=SpeechState.COMPLETED,
            )

        except Exception as e:
            await self.metrics.record_request_failure(request.session_id)
            await self.events.speech_failed(
                session_id=request.session_id,
                request_id=request.request_id,
                error=str(e),
                retryable=isinstance(e, SynthesisError) and e.retryable,
            )
            
            logger.error(f"Synthesis failed for {request.request_id}: {e}")
            raise

    async def stream(
        self,
        request: SpeechRequest,
    ) -> AsyncGenerator[AudioChunk, None]:
        """
        Synthesize and stream speech chunks.
        
        Args:
            request: Speech synthesis request
        
        Yields:
            AudioChunk objects
        
        Raises:
            TTSException: If synthesis fails
        """
        if not self._initialized:
            await self.initialize()

        start_time = time.time()
        await self.metrics.record_request_start(request.session_id)

        try:
            # Publish start event
            await self.events.speech_started(
                session_id=request.session_id,
                request_id=request.request_id,
                text=request.text,
                voice_name=request.voice_name or self.config.VOICE_NAME,
            )

            # Create audio streamer
            streamer = await self.stream_manager.create_stream(
                stream_id=request.request_id,
                config=self.config,
            )

            # Stream from provider
            first_chunk = True
            chunk_count = 0
            total_bytes = 0

            async for chunk in self.provider.synthesize_stream(
                text=request.text,
                voice_name=request.voice_name or self.config.VOICE_NAME,
                rate=request.rate,
                pitch=request.pitch,
                volume=request.volume,
                style=request.style,
                use_ssml=request.use_ssml,
            ):
                if first_chunk:
                    first_audio_latency_ms = (time.time() - start_time) * 1000
                    await self.performance.record_first_audio_latency(first_audio_latency_ms)
                    first_chunk = False

                # Publish chunk event
                await self.events.speech_chunk(
                    session_id=request.session_id,
                    request_id=request.request_id,
                    sequence=chunk.sequence,
                    chunk_size=chunk.size_bytes,
                )

                chunk_count += 1
                total_bytes += chunk.size_bytes

                yield chunk

            # Record metrics
            total_generation_ms = (time.time() - start_time) * 1000
            
            await self.metrics.record_request_success(
                session_id=request.session_id,
                first_audio_latency_ms=first_audio_latency_ms if not first_chunk else 0.0,
                total_generation_ms=total_generation_ms,
                characters=len(request.text),
                audio_duration_seconds=0.0,
                audio_size_bytes=total_bytes,
                cached=False,
            )

            # Publish completion event
            await self.events.speech_completed(
                session_id=request.session_id,
                request_id=request.request_id,
                audio_duration_seconds=0.0,
                audio_size_bytes=total_bytes,
                generation_time_ms=total_generation_ms,
                cached=False,
            )

            logger.info(
                f"Streaming complete for {request.request_id}: "
                f"{chunk_count} chunks, {total_bytes} bytes in {total_generation_ms:.1f}ms"
            )

        except Exception as e:
            await self.metrics.record_request_failure(request.session_id)
            await self.events.speech_failed(
                session_id=request.session_id,
                request_id=request.request_id,
                error=str(e),
                retryable=isinstance(e, SynthesisError) and e.retryable,
            )
            
            logger.error(f"Streaming failed for {request.request_id}: {e}")
            raise

    async def synthesize_with_persona(
        self,
        text: str,
        session_id: str,
        persona_type: PersonaType,
    ) -> SpeechResponse:
        """
        Synthesize speech using a specific persona.
        
        Args:
            text: Text to synthesize
            session_id: Session ID
            persona_type: Interviewer persona type
        
        Returns:
            SpeechResponse
        """
        # Get persona voice profile
        persona = self.persona_manager.get_persona(persona_type)

        # Build request
        request = SpeechRequest(
            session_id=session_id,
            text=text,
            voice_name=persona.voice_name,
            rate=persona.rate,
            pitch=persona.pitch,
            volume=persona.volume,
            style=persona.style,
        )

        return await self.synthesize(request)

    async def cancel(self, request_id: str) -> bool:
        """
        Cancel active synthesis request.
        
        Args:
            request_id: Request ID to cancel
        
        Returns:
            True if request was cancelled
        """
        async with self._lock:
            if request_id in self._active_requests:
                task = self._active_requests.pop(request_id)
                task.cancel()
                logger.info(f"Cancelled request: {request_id}")
                return True
            return False

    async def health(self) -> TTSHealth:
        """
        Get TTS service health status.
        
        Returns:
            TTSHealth object
        """
        return await self.performance.get_health_status()

    async def get_status(self) -> dict:
        """
        Get comprehensive service status.
        
        Returns:
            Dictionary with service status
        """
        health = await self.health()
        cache_stats = self.cache.get_stats()
        aggregate_metrics = await self.metrics.get_aggregate_metrics()
        performance_report = await self.performance.get_performance_report()

        return {
            "initialized": self._initialized,
            "health": health.to_dict(),
            "cache": cache_stats,
            "metrics": aggregate_metrics,
            "performance": performance_report,
            "active_requests": len(self._active_requests),
            "voices_loaded": self.voice_manager.get_voice_count(),
            "personas_available": len(self.persona_manager.list_personas()),
        }


# Global speech service singleton
_speech_service: Optional[SpeechService] = None


def get_speech_service() -> SpeechService:
    """Get global speech service singleton."""
    global _speech_service
    if _speech_service is None:
        _speech_service = SpeechService()
    return _speech_service


def reset_speech_service() -> None:
    """Reset speech service (useful for testing)."""
    global _speech_service
    _speech_service = None
