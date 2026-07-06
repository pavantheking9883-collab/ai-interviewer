"""
Speech Recognition Service - Component 3

Main service for converting speech segments to transcripts.

Responsibilities:
  - Accept speech segments
  - Coordinate transcription
  - Normalize text
  - Validate results
  - Collect metrics
  - Publish events
"""

import asyncio
import logging
import time
from datetime import datetime
from typing import Optional

from app.infrastructure.audio.vad_segmenter import SpeechSegment

from .config import get_stt_config
from .models import Transcript, TranscriptMetadata, TranscriptionResult, TranscriptionError
from .whisper_manager import get_whisper_manager, initialize_whisper_manager
from .normalizer import TranscriptNormalizer
from .validator import TranscriptValidator
from .metrics import get_metrics_collector

logger = logging.getLogger(__name__)


class SpeechRecognitionService:
    """
    Main speech recognition service.
    Converts speech segments to transcripts.
    """

    def __init__(self):
        """Initialize service."""
        self._config = get_stt_config()
        self._normalizer = TranscriptNormalizer()
        self._validator = TranscriptValidator()
        self._metrics = get_metrics_collector()
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize service and load model."""
        if self._initialized:
            return

        try:
            manager = await get_whisper_manager()
            await initialize_whisper_manager(self._config)
            self._initialized = True
            logger.info("SpeechRecognitionService initialized")
        except Exception as e:
            logger.error(f"Failed to initialize service: {e}")
            raise

    async def recognize(
        self,
        segment: SpeechSegment,
        language_override: Optional[str] = None,
    ) -> TranscriptionResult:
        """
        Recognize speech from a segment.

        Args:
            segment: Speech segment from VAD
            language_override: Override detected language

        Returns:
            TranscriptionResult with transcript or error
        """
        if not self._initialized:
            await self.initialize()

        start_time = time.time()
        queue_wait_ms = 0.0  # TODO: Get from queue if using streaming

        try:
            # Get manager and model
            manager = await get_whisper_manager()

            # Transcribe
            transcription_start = time.time()
            
            result = await manager.transcribe(
                segment.audio_data,
                language=language_override or self._config.language,
            )

            processing_time_ms = (time.time() - transcription_start) * 1000

            # Extract text and metadata
            text = result.get("text", "").strip()
            language = result.get("language", "en")
            language_prob = result.get("language_probability", 0.0)

            # Normalize
            normalized_text = await self._normalizer.normalize(text)

            # Validate
            validation = await self._validator.validate(normalized_text)
            
            if not validation.is_valid:
                return TranscriptionResult(
                    success=False,
                    error=TranscriptionError(
                        error_code="VALIDATION_FAILED",
                        error_message=validation.reason,
                        is_retryable=False,
                    ),
                )

            # Create transcript
            metadata = TranscriptMetadata(
                stream_id=segment.stream_id,
                session_id=segment.session_id,
                language=language,
                language_probability=language_prob,
                confidence=min(language_prob, 1.0),
                duration_ms=segment.duration_ms,
                processing_time_ms=processing_time_ms,
                queue_wait_ms=queue_wait_ms,
                word_count=len(normalized_text.split()),
                character_count=len(normalized_text),
                created_at=datetime.now(),
            )

            transcript = Transcript(text=normalized_text, metadata=metadata)

            # Record metrics
            await self._metrics.record_recognition(
                stream_id=segment.stream_id,
                duration_ms=segment.duration_ms,
                processing_time_ms=processing_time_ms,
                confidence=metadata.confidence,
                word_count=metadata.word_count,
            )

            logger.info(
                f"Recognition complete: stream={segment.stream_id}, "
                f"duration={segment.duration_ms:.0f}ms, "
                f"latency={processing_time_ms:.0f}ms"
            )

            return TranscriptionResult(success=True, transcript=transcript)

        except TranscriptionError as e:
            await self._metrics.record_error(
                stream_id=segment.stream_id,
                error_code=e.error_code,
            )
            logger.error(f"Recognition error: {e}")
            return TranscriptionResult(success=False, error=e)

        except Exception as e:
            error = TranscriptionError(
                error_code="RECOGNITION_FAILED",
                error_message=str(e),
                is_retryable=True,
            )
            await self._metrics.record_error(
                stream_id=segment.stream_id,
                error_code="RECOGNITION_FAILED",
            )
            logger.error(f"Unexpected error: {e}")
            return TranscriptionResult(success=False, error=error)

    async def shutdown(self) -> None:
        """Shutdown service."""
        try:
            manager = await get_whisper_manager()
            await manager.shutdown()
            self._initialized = False
            logger.info("SpeechRecognitionService shutdown complete")
        except Exception as e:
            logger.error(f"Error during shutdown: {e}")
