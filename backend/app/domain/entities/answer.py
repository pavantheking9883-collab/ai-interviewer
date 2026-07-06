"""
Answer Entity

Represents a user's answer to an interview question.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.domain.entities.base import Entity
from app.domain.value_objects import Duration


@dataclass
class Answer(Entity):
    """
    Answer domain entity.
    
    Represents a user's answer to a question with text, audio, and metadata.
    
    Business Rules:
    - Answer must belong to a session and question
    - Must have answer text (transcription)
    - Can optionally have audio URL
    - Tracks transcription confidence
    - Records answer timestamp and duration
    """
    
    session_id: UUID
    question_id: UUID
    answer_text: str
    audio_url: str | None = None
    transcription_confidence: float | None = None
    answered_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    duration_seconds: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self) -> None:
        """Validate answer on creation."""
        if not self.answer_text or not self.answer_text.strip():
            raise ValueError("Answer text cannot be empty")
        
        if self.transcription_confidence is not None:
            if not isinstance(self.transcription_confidence, (int, float)):
                raise TypeError(
                    f"transcription_confidence must be numeric, "
                    f"got {type(self.transcription_confidence)}"
                )
            if not 0 <= self.transcription_confidence <= 1:
                raise ValueError(
                    f"transcription_confidence must be between 0 and 1, "
                    f"got {self.transcription_confidence}"
                )
        
        if self.duration_seconds is not None:
            if not isinstance(self.duration_seconds, int):
                raise TypeError(
                    f"duration_seconds must be int, got {type(self.duration_seconds)}"
                )
            if self.duration_seconds < 0:
                raise ValueError(
                    f"duration_seconds cannot be negative, got {self.duration_seconds}"
                )
        
        if not isinstance(self.metadata, dict):
            raise TypeError(f"metadata must be dict, got {type(self.metadata)}")
    
    def get_duration(self) -> Duration | None:
        """
        Get answer duration as Duration value object.
        
        Returns:
            Duration if duration_seconds is set, None otherwise
        """
        if self.duration_seconds is None:
            return None
        return Duration(self.duration_seconds)
    
    def update_audio_url(self, url: str) -> None:
        """
        Update audio URL after upload.
        
        Args:
            url: Audio file URL
        """
        if not url or not url.strip():
            raise ValueError("Audio URL cannot be empty")
        
        self.audio_url = url.strip()
        self._mark_updated()
    
    def update_transcription(
        self,
        text: str,
        confidence: float | None = None
    ) -> None:
        """
        Update transcription text and confidence.
        
        Args:
            text: New transcription text
            confidence: Optional confidence score (0-1)
            
        Raises:
            ValueError: If text is empty or confidence out of range
        """
        if not text or not text.strip():
            raise ValueError("Transcription text cannot be empty")
        
        if confidence is not None:
            if not 0 <= confidence <= 1:
                raise ValueError(
                    f"Confidence must be between 0 and 1, got {confidence}"
                )
        
        self.answer_text = text.strip()
        self.transcription_confidence = confidence
        self._mark_updated()
    
    def update_metadata(self, key: str, value: Any) -> None:
        """
        Update answer metadata.
        
        Args:
            key: Metadata key
            value: Metadata value
        """
        self.metadata[key] = value
        self._mark_updated()
    
    def get_metadata(self, key: str, default: Any = None) -> Any:
        """
        Get value from answer metadata.
        
        Args:
            key: Metadata key
            default: Default value if key not found
            
        Returns:
            Metadata value or default
        """
        return self.metadata.get(key, default)
    
    @property
    def word_count(self) -> int:
        """Get word count of answer text."""
        return len(self.answer_text.split())
    
    @property
    def has_audio(self) -> bool:
        """Check if answer has audio recording."""
        return self.audio_url is not None
    
    @property
    def is_confident_transcription(self, threshold: float = 0.8) -> bool:
        """
        Check if transcription confidence meets threshold.
        
        Args:
            threshold: Minimum confidence (default 0.8)
            
        Returns:
            True if confidence >= threshold or confidence not set
        """
        if self.transcription_confidence is None:
            return True  # Assume confident if not specified
        return self.transcription_confidence >= threshold
    
    def __str__(self) -> str:
        """Return string representation."""
        preview = self.answer_text[:50]
        if len(self.answer_text) > 50:
            preview += "..."
        return f"Answer({preview})"
    
    def __repr__(self) -> str:
        """Return representation."""
        return (
            f"Answer(id={self.id}, session_id={self.session_id}, "
            f"question_id={self.question_id}, words={self.word_count})"
        )
