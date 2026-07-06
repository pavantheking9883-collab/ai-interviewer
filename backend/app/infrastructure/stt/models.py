"""
STT Data Models - Component 3

Pydantic models for transcript data and results.

Models:
  - Transcript: Complete transcript with metadata
  - TranscriptMetadata: Metadata about transcription
  - TranscriptionResult: Success/failure result
  - TranscriptionError: Error details
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
from enum import Enum
import uuid


class LanguageCode(str, Enum):
    """Supported languages."""
    ENGLISH = "en"
    TELUGU = "te"
    HINDI = "hi"
    AUTO = "auto"


@dataclass
class TranscriptMetadata:
    """Metadata about the transcription."""
    
    transcript_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    stream_id: str = ""
    session_id: str = ""
    
    # Recognition
    language: str = "en"
    language_probability: float = 0.0
    confidence: float = 0.0
    
    # Timing
    duration_ms: float = 0.0
    processing_time_ms: float = 0.0
    queue_wait_ms: float = 0.0
    
    # Content
    word_count: int = 0
    character_count: int = 0
    segment_count: int = 0
    
    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "transcript_id": self.transcript_id,
            "stream_id": self.stream_id,
            "session_id": self.session_id,
            "language": self.language,
            "language_probability": self.language_probability,
            "confidence": self.confidence,
            "duration_ms": self.duration_ms,
            "processing_time_ms": self.processing_time_ms,
            "queue_wait_ms": self.queue_wait_ms,
            "word_count": self.word_count,
            "character_count": self.character_count,
            "segment_count": self.segment_count,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class Transcript:
    """Complete transcript with text and metadata."""
    
    text: str = ""
    metadata: TranscriptMetadata = field(default_factory=TranscriptMetadata)
    
    @property
    def transcript_id(self) -> str:
        """Get transcript ID."""
        return self.metadata.transcript_id
    
    @property
    def stream_id(self) -> str:
        """Get stream ID."""
        return self.metadata.stream_id
    
    @property
    def session_id(self) -> str:
        """Get session ID."""
        return self.metadata.session_id
    
    @property
    def language(self) -> str:
        """Get detected language."""
        return self.metadata.language
    
    @property
    def confidence(self) -> float:
        """Get recognition confidence."""
        return self.metadata.confidence
    
    @property
    def duration_ms(self) -> float:
        """Get audio duration."""
        return self.metadata.duration_ms
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "text": self.text,
            "metadata": self.metadata.to_dict(),
        }
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        import json
        return json.dumps(self.to_dict())


@dataclass
class TranscriptionResult:
    """Result of transcription operation."""
    
    success: bool = True
    transcript: Optional[Transcript] = None
    error: Optional[Exception] = None
    retry_count: int = 0
    
    @property
    def text(self) -> Optional[str]:
        """Get transcript text if successful."""
        return self.transcript.text if self.transcript else None
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "success": self.success,
            "transcript": self.transcript.to_dict() if self.transcript else None,
            "error": str(self.error) if self.error else None,
            "retry_count": self.retry_count,
        }


@dataclass
class TranscriptionError(Exception):
    """Custom exception for transcription errors."""
    
    error_code: str = ""
    error_message: str = ""
    retry_count: int = 0
    is_retryable: bool = True
    
    def __init__(
        self,
        error_code: str,
        error_message: str,
        retry_count: int = 0,
        is_retryable: bool = True,
    ):
        self.error_code = error_code
        self.error_message = error_message
        self.retry_count = retry_count
        self.is_retryable = is_retryable
        super().__init__(error_message)
    
    def __str__(self) -> str:
        """String representation."""
        return f"TranscriptionError({self.error_code}): {self.error_message}"
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "error_code": self.error_code,
            "error_message": self.error_message,
            "retry_count": self.retry_count,
            "is_retryable": self.is_retryable,
        }
