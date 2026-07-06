"""
Timestamp Generator

Generates precise audio timestamps for:
  - Word-level synchronization (lip-sync)
  - Sentence boundaries (subtitle timing)
  - Phoneme-level precision (avatar mouth shapes)

Enables real-time animation of avatars and subtitle generation.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class Timestamp:
    """Audio timestamp entry."""
    
    start_ms: float
    end_ms: float
    text: str
    level: str  # word, sentence, phoneme
    phoneme: Optional[str] = None


@dataclass
class TimestampSequence:
    """Complete timestamp sequence for audio."""
    
    audio_id: str
    total_duration_ms: float
    timestamps: list[Timestamp] = field(default_factory=list)
    
    def add_timestamp(
        self,
        start_ms: float,
        end_ms: float,
        text: str,
        level: str = "word",
        phoneme: Optional[str] = None,
    ) -> None:
        """Add timestamp entry."""
        ts = Timestamp(
            start_ms=start_ms,
            end_ms=end_ms,
            text=text,
            level=level,
            phoneme=phoneme,
        )
        self.timestamps.append(ts)
    
    def to_vtt(self) -> str:
        """Convert to WebVTT format for subtitles."""
        vtt = "WEBVTT\n\n"
        
        for ts in self.timestamps:
            if ts.level == "sentence":
                start_time = self._ms_to_vtt(ts.start_ms)
                end_time = self._ms_to_vtt(ts.end_ms)
                vtt += f"{start_time} --> {end_time}\n{ts.text}\n\n"
        
        return vtt
    
    def to_json(self) -> dict:
        """Convert to JSON for API response."""
        return {
            "audio_id": self.audio_id,
            "total_duration_ms": self.total_duration_ms,
            "timestamps": [
                {
                    "start_ms": ts.start_ms,
                    "end_ms": ts.end_ms,
                    "text": ts.text,
                    "level": ts.level,
                    "phoneme": ts.phoneme,
                }
                for ts in self.timestamps
            ],
        }
    
    @staticmethod
    def _ms_to_vtt(ms: float) -> str:
        """Convert milliseconds to VTT timestamp."""
        total_seconds = ms / 1000
        hours = int(total_seconds // 3600)
        minutes = int((total_seconds % 3600) // 60)
        seconds = int(total_seconds % 60)
        millis = int(ms % 1000)
        
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{millis:03d}"


class TimestampGenerator:
    """
    Generates precise timestamps for audio synchronization.
    """
    
    def __init__(self):
        """Initialize generator."""
        logger.info("TimestampGenerator initialized")
    
    async def generate_from_text(
        self,
        audio_id: str,
        text: str,
        speaking_rate: float = 1.0,
    ) -> TimestampSequence:
        """
        Generate timestamps from text and estimated speaking rate.
        
        Args:
            audio_id: Unique audio identifier
            text: Full text that was synthesized
            speaking_rate: Speaking rate multiplier (1.0 = normal)
        
        Returns:
            TimestampSequence with word and sentence timestamps
        """
        sequence = TimestampSequence(audio_id=audio_id, total_duration_ms=0.0)
        
        # Split text into sentences
        sentences = self._split_sentences(text)
        
        current_time_ms = 0.0
        
        for sentence in sentences:
            sentence_start = current_time_ms
            
            # Split sentence into words
            words = sentence.split()
            
            # Estimate duration per word
            avg_word_duration_ms = self._estimate_word_duration(speaking_rate)
            
            for word in words:
                word_start = current_time_ms
                word_duration = len(word) * (avg_word_duration_ms / 5)  # Adjust for word length
                word_end = word_start + word_duration
                
                # Add word-level timestamp
                sequence.add_timestamp(
                    start_ms=word_start,
                    end_ms=word_end,
                    text=word,
                    level="word",
                )
                
                current_time_ms = word_end + 50  # Small gap between words
            
            # Add sentence-level timestamp
            sequence.add_timestamp(
                start_ms=sentence_start,
                end_ms=current_time_ms,
                text=sentence,
                level="sentence",
            )
            
            current_time_ms += 100  # Gap between sentences
        
        sequence.total_duration_ms = current_time_ms
        
        logger.debug(
            f"Generated timestamps: {audio_id}, "
            f"{len(sequence.timestamps)} entries, "
            f"duration={sequence.total_duration_ms:.1f}ms"
        )
        
        return sequence
    
    def _split_sentences(self, text: str) -> list[str]:
        """Split text into sentences."""
        import re
        # Split on sentence endings
        sentences = re.split(r'[.!?]+', text)
        # Filter empty strings and strip whitespace
        return [s.strip() for s in sentences if s.strip()]
    
    def _estimate_word_duration(self, speaking_rate: float) -> float:
        """
        Estimate average word duration in milliseconds.
        
        Normal speaking rate: ~150 words per minute
        = 1 word per 400ms
        """
        base_duration = 400  # ms per word at normal rate
        return base_duration / speaking_rate
    
    async def generate_from_alignment(
        self,
        audio_id: str,
        text: str,
        alignment_data: list[dict],
    ) -> TimestampSequence:
        """
        Generate timestamps from alignment data (more accurate).
        
        Args:
            audio_id: Audio identifier
            text: Full text
            alignment_data: List of {start_ms, end_ms, text} from alignment model
        
        Returns:
            TimestampSequence
        """
        sequence = TimestampSequence(
            audio_id=audio_id,
            total_duration_ms=max(
                (a.get("end_ms", 0) for a in alignment_data),
                default=0,
            ),
        )
        
        # Add word-level timestamps from alignment
        for alignment in alignment_data:
            sequence.add_timestamp(
                start_ms=alignment.get("start_ms", 0),
                end_ms=alignment.get("end_ms", 0),
                text=alignment.get("text", ""),
                level="word",
            )
        
        # Group into sentences
        current_sentence = []
        sentence_start = None
        
        for ts in sequence.timestamps:
            if ts.text.endswith(('.', '!', '?')):
                current_sentence.append(ts.text)
                sentence_end = ts.end_ms
                
                # Add sentence timestamp
                full_sentence = ' '.join(current_sentence)
                sequence.add_timestamp(
                    start_ms=sentence_start or ts.start_ms,
                    end_ms=sentence_end,
                    text=full_sentence,
                    level="sentence",
                )
                
                current_sentence = []
                sentence_start = None
            else:
                if not current_sentence:
                    sentence_start = ts.start_ms
                current_sentence.append(ts.text)
        
        logger.debug(
            f"Generated aligned timestamps: {audio_id}, "
            f"{len([t for t in sequence.timestamps if t.level == 'word'])} words"
        )
        
        return sequence
    
    async def generate_phoneme_timestamps(
        self,
        audio_id: str,
        text: str,
        phoneme_alignment: list[dict],
    ) -> TimestampSequence:
        """
        Generate phoneme-level timestamps for precise avatar mouth shapes.
        
        Args:
            audio_id: Audio identifier
            text: Full text
            phoneme_alignment: List of {start_ms, end_ms, phoneme} entries
        
        Returns:
            TimestampSequence with phoneme-level precision
        """
        sequence = TimestampSequence(
            audio_id=audio_id,
            total_duration_ms=max(
                (p.get("end_ms", 0) for p in phoneme_alignment),
                default=0,
            ),
        )
        
        for phoneme_data in phoneme_alignment:
            sequence.add_timestamp(
                start_ms=phoneme_data.get("start_ms", 0),
                end_ms=phoneme_data.get("end_ms", 0),
                text="",
                level="phoneme",
                phoneme=phoneme_data.get("phoneme", ""),
            )
        
        logger.debug(
            f"Generated phoneme timestamps: {audio_id}, "
            f"{len(phoneme_alignment)} phonemes"
        )
        
        return sequence


# Global generator singleton
_timestamp_generator: Optional[TimestampGenerator] = None


def get_timestamp_generator() -> TimestampGenerator:
    """Get global timestamp generator singleton."""
    global _timestamp_generator
    if _timestamp_generator is None:
        _timestamp_generator = TimestampGenerator()
    return _timestamp_generator
