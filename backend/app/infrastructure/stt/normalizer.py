"""
Transcript Normalizer - Component 6

Cleans and normalizes transcribed text.
Removes filler words, fixes formatting, normalizes common patterns.
"""

import re
import logging
import asyncio

logger = logging.getLogger(__name__)


class TranscriptNormalizer:
    """Normalizes transcripts for quality and consistency."""

    # Filler words to remove
    FILLER_WORDS = {
        "uh", "um", "umm", "uh-huh", "uh huh",
        "hmm", "hmm-hmm", "ah", "err", "er",
        "you know", "like", "basically",
    }

    def __init__(self):
        """Initialize normalizer."""
        self._lock = asyncio.Lock()

    async def normalize(self, text: str) -> str:
        """
        Normalize transcript text.

        Args:
            text: Raw transcript text

        Returns:
            Normalized text
        """
        async with self._lock:
            if not text:
                return ""

            # Step 1: Remove filler words
            text = await self._remove_filler_words(text)

            # Step 2: Fix punctuation
            text = await self._fix_punctuation(text)

            # Step 3: Fix spacing
            text = await self._fix_spacing(text)

            # Step 4: Normalize numbers and patterns
            text = await self._normalize_patterns(text)

            # Step 5: Fix capitalization
            text = await self._fix_capitalization(text)

            return text.strip()

    async def _remove_filler_words(self, text: str) -> str:
        """Remove common filler words."""
        # Sort by length (longest first) to avoid partial matches
        sorted_fillers = sorted(
            self.FILLER_WORDS,
            key=len,
            reverse=True,
        )

        for filler in sorted_fillers:
            # Case-insensitive word boundary replacement
            pattern = rf"\b{re.escape(filler)}\b"
            text = re.sub(pattern, "", text, flags=re.IGNORECASE)

        return text

    async def _fix_punctuation(self, text: str) -> str:
        """Fix punctuation issues."""
        # Remove duplicate punctuation
        text = re.sub(r"\.{2,}", ".", text)
        text = re.sub(r"!{2,}", "!", text)
        text = re.sub(r"\?{2,}", "?", text)

        # Add space after punctuation if missing
        text = re.sub(r"([.!?])([A-Z])", r"\1 \2", text)

        return text

    async def _fix_spacing(self, text: str) -> str:
        """Fix spacing issues."""
        # Remove multiple spaces
        text = re.sub(r"\s{2,}", " ", text)

        # Remove spaces before punctuation
        text = re.sub(r"\s+([.!?,;:])", r"\1", text)

        return text

    async def _normalize_patterns(self, text: str) -> str:
        """Normalize common patterns like numbers, emails, URLs."""
        # Normalize numbers (remove extra spaces/commas)
        text = re.sub(r"(\d)\s+(\d)", r"\1\2", text)

        # Normalize phone numbers
        text = re.sub(
            r"\b(\d{3})\s*-?\s*(\d{3})\s*-?\s*(\d{4})\b",
            r"\1-\2-\3",
            text,
        )

        # Normalize email-like patterns (but be conservative)
        text = re.sub(
            r"(\w+)\s+@\s+(\w+)\s+\.\s+(\w+)",
            r"\1@\2.\3",
            text,
        )

        return text

    async def _fix_capitalization(self, text: str) -> str:
        """Fix capitalization issues."""
        if not text:
            return text

        # Capitalize first letter
        text = text[0].upper() + text[1:] if len(text) > 1 else text.upper()

        # Don't over-capitalize acronyms (be conservative)
        return text
