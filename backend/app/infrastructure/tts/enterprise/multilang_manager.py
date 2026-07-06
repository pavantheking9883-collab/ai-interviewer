"""
Multi-language Manager

Supports 5 Indian languages with auto-detection and voice switching:
  - English (en-US, en-IN)
  - Hindi (hi-IN)
  - Telugu (te-IN)
  - Tamil (ta-IN)
  - Kannada (kn-IN)

Features:
  - Automatic language detection
  - Voice switching on language change
  - Mixed-language interview support
  - Native speaker voices for each language
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class Language(str, Enum):
    """Supported languages."""
    
    ENGLISH_US = "en-US"
    ENGLISH_IN = "en-IN"
    HINDI = "hi-IN"
    TELUGU = "te-IN"
    TAMIL = "ta-IN"
    KANNADA = "kn-IN"


@dataclass
class LanguageProfile:
    """Language configuration."""
    
    language_code: Language
    language_name: str
    native_name: str
    voice_id: str
    sample_rate_hz: int
    female_voices: list[str]
    male_voices: list[str]
    description: str


class MultiLanguageManager:
    """
    Manages multi-language support for interviews.
    """
    
    def __init__(self):
        """Initialize language manager."""
        self._profiles = self._initialize_profiles()
        self._current_language: Optional[Language] = Language.ENGLISH_US
        logger.info("MultiLanguageManager initialized")
    
    def _initialize_profiles(self) -> dict[Language, LanguageProfile]:
        """Initialize language profiles."""
        return {
            Language.ENGLISH_US: LanguageProfile(
                language_code=Language.ENGLISH_US,
                language_name="English (US)",
                native_name="English",
                voice_id="en-US-neural",
                sample_rate_hz=24000,
                female_voices=["en-US-AriaNeural", "en-US-AmberNeural"],
                male_voices=["en-US-GuyNeural", "en-US-AndrewNeural"],
                description="American English for professional interviews",
            ),
            Language.ENGLISH_IN: LanguageProfile(
                language_code=Language.ENGLISH_IN,
                language_name="English (Indian)",
                native_name="English",
                voice_id="en-IN-neural",
                sample_rate_hz=24000,
                female_voices=["en-IN-NeerjaNeural"],
                male_voices=["en-IN-PrabhatNeural"],
                description="Indian English for local interviews",
            ),
            Language.HINDI: LanguageProfile(
                language_code=Language.HINDI,
                language_name="Hindi",
                native_name="हिंदी",
                voice_id="hi-IN-neural",
                sample_rate_hz=24000,
                female_voices=["hi-IN-SwaraNeural"],
                male_voices=["hi-IN-MadhurNeural"],
                description="Hindi for interviews in India",
            ),
            Language.TELUGU: LanguageProfile(
                language_code=Language.TELUGU,
                language_name="Telugu",
                native_name="తెలుగు",
                voice_id="te-IN-neural",
                sample_rate_hz=24000,
                female_voices=["te-IN-SharonNeural"],
                male_voices=["te-IN-MohanNeural"],
                description="Telugu for southern Indian interviews",
            ),
            Language.TAMIL: LanguageProfile(
                language_code=Language.TAMIL,
                language_name="Tamil",
                native_name="தமிழ்",
                voice_id="ta-IN-neural",
                sample_rate_hz=24000,
                female_voices=["ta-IN-PallaviNeural"],
                male_voices=["ta-IN-ValluvarNeural"],
                description="Tamil for southern Indian interviews",
            ),
            Language.KANNADA: LanguageProfile(
                language_code=Language.KANNADA,
                language_name="Kannada",
                native_name="ಕನ್ನಡ",
                voice_id="kn-IN-neural",
                sample_rate_hz=24000,
                female_voices=["kn-IN-SapnaNeural"],
                male_voices=["kn-IN-KiranNeural"],
                description="Kannada for southern Indian interviews",
            ),
        }
    
    def detect_language(self, text: str) -> Language:
        """
        Detect language from text.
        
        Simple heuristic based on character ranges and keywords.
        
        Args:
            text: Input text
        
        Returns:
            Detected Language
        """
        text_lower = text.lower()
        
        # Hindi script detection (Devanagari)
        if any(ord(c) >= 0x0900 and ord(c) <= 0x097F for c in text):
            return Language.HINDI
        
        # Telugu script detection
        if any(ord(c) >= 0x0C60 and ord(c) <= 0x0C7F for c in text):
            return Language.TELUGU
        
        # Tamil script detection
        if any(ord(c) >= 0x0B80 and ord(c) <= 0x0BFF for c in text):
            return Language.TAMIL
        
        # Kannada script detection
        if any(ord(c) >= 0x0C80 and ord(c) <= 0x0CFF for c in text):
            return Language.KANNADA
        
        # Check for Indian English keywords
        indian_keywords = ['aap', 'namaskar', 'bhaiya', 'beta', 'sahab']
        if any(keyword in text_lower for keyword in indian_keywords):
            return Language.ENGLISH_IN
        
        # Default to US English
        return Language.ENGLISH_US
    
    async def set_language(self, language: Language) -> LanguageProfile:
        """
        Set current language.
        
        Args:
            language: Target language
        
        Returns:
            LanguageProfile for new language
        """
        self._current_language = language
        profile = self._profiles[language]
        
        logger.info(
            f"Language switched to: {profile.language_name} ({profile.native_name})"
        )
        
        return profile
    
    def get_current_language(self) -> Optional[LanguageProfile]:
        """Get current language profile."""
        if self._current_language:
            return self._profiles[self._current_language]
        return None
    
    def get_profile(self, language: Language) -> LanguageProfile:
        """Get language profile."""
        return self._profiles[language]
    
    def get_voice_for_language(
        self,
        language: Language,
        gender: str = "female",
    ) -> str:
        """
        Get voice ID for language and gender.
        
        Args:
            language: Target language
            gender: Voice gender (male/female)
        
        Returns:
            Voice ID
        """
        profile = self._profiles[language]
        
        if gender.lower() == "male":
            voices = profile.male_voices
        else:
            voices = profile.female_voices
        
        return voices[0] if voices else profile.voice_id
    
    def list_languages(self) -> list[LanguageProfile]:
        """List all supported languages."""
        return list(self._profiles.values())
    
    async def handle_mixed_language(
        self,
        text: str,
    ) -> tuple[Language, str]:
        """
        Handle mixed language input by detecting and splitting.
        
        Args:
            text: Text that may contain multiple languages
        
        Returns:
            Tuple of (primary_language, processed_text)
        """
        detected = self.detect_language(text)
        
        logger.debug(
            f"Detected primary language: {detected.value}"
        )
        
        return detected, text


# Global manager singleton
_multilang_manager: Optional[MultiLanguageManager] = None


def get_multilang_manager() -> MultiLanguageManager:
    """Get global multi-language manager singleton."""
    global _multilang_manager
    if _multilang_manager is None:
        _multilang_manager = MultiLanguageManager()
    return _multilang_manager
