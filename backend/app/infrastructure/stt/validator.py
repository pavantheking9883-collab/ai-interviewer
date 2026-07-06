"""
Transcript Validator - Component 7

Validates transcript quality and sanity checks.
Detects errors, noise, and invalid transcripts.
"""

import logging
import asyncio
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of transcript validation."""
    
    is_valid: bool = True
    reason: Optional[str] = None
    warnings: list = None


class TranscriptValidator:
    """Validates transcripts for quality."""

    def __init__(
        self,
        min_length: int = 3,
        max_length: int = 10000,
        min_confidence: float = 0.5,
    ):
        """Initialize validator."""
        self.min_length = min_length
        self.max_length = max_length
        self.min_confidence = min_confidence
        self._lock = asyncio.Lock()
        self._prev_transcripts: dict = {}  # Track for duplicates

    async def validate(
        self,
        text: str,
        stream_id: Optional[str] = None,
        confidence: Optional[float] = None,
    ) -> ValidationResult:
        """
        Validate transcript.

        Args:
            text: Transcript text
            stream_id: Stream identifier (for duplicate detection)
            confidence: Recognition confidence

        Returns:
            ValidationResult
        """
        async with self._lock:
            warnings = []

            # Check 1: Empty transcript
            if not text or not text.strip():
                return ValidationResult(
                    is_valid=False,
                    reason="Empty transcript",
                )

            # Check 2: Too short
            if len(text) < self.min_length:
                return ValidationResult(
                    is_valid=False,
                    reason=f"Transcript too short ({len(text)} < {self.min_length})",
                )

            # Check 3: Too long (likely error)
            if len(text) > self.max_length:
                warnings.append(f"Transcript unusually long ({len(text)} > {self.max_length})")

            # Check 4: Mostly noise/non-words
            if await self._is_noise(text):
                return ValidationResult(
                    is_valid=False,
                    reason="Transcript appears to be noise",
                )

            # Check 5: Confidence below threshold
            if confidence is not None and confidence < self.min_confidence:
                warnings.append(f"Low confidence ({confidence:.2f} < {self.min_confidence})")

            # Check 6: Duplicate detection
            if stream_id and await self._is_duplicate(stream_id, text):
                warnings.append("Duplicate transcript detected")

            return ValidationResult(
                is_valid=len(warnings) == 0,
                reason=None,
                warnings=warnings,
            )

    async def _is_noise(self, text: str) -> bool:
        """Check if transcript is noise."""
        if not text:
            return True

        # Check for nonsense patterns
        nonsense_patterns = [
            r"^[a-z]\s+[a-z](\s+[a-z])+$",  # Single letters
            r"^[^aeiou\s]+$",  # No vowels
            r"^[\W_]+$",  # Only symbols
        ]

        for pattern in nonsense_patterns:
            import re

            if re.match(pattern, text.lower()):
                return True

        return False

    async def _is_duplicate(self, stream_id: str, text: str) -> bool:
        """Check for duplicate transcript in stream."""
        if stream_id not in self._prev_transcripts:
            self._prev_transcripts[stream_id] = []

        # Keep only last 10 transcripts
        prev = self._prev_transcripts[stream_id]
        if len(prev) > 10:
            prev.pop(0)

        # Check for exact match
        if text in prev:
            return True

        # Add current
        prev.append(text)
        return False
