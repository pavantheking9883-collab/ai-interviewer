"""
Voice Manager - Component 3

Singleton voice manager for TTS layer.
Handles voice discovery, selection, and caching.

Responsibilities:
  - Load available voices from providers
  - Voice selection and validation
  - Voice profile caching
  - Thread-safe operations
  - Lazy initialization
  - Provider abstraction

Supports:
  - Microsoft Edge TTS (current)
  - Azure TTS (future)
  - ElevenLabs (future)
  - OpenAI TTS (future)
"""

from __future__ import annotations

import asyncio
import logging
from typing import Dict, List, Optional

from .config import TTSConfig, get_tts_config
from .exceptions import VoiceNotFoundError
from .models import VoiceGender, VoiceProfile, VoiceProvider, VoiceStyle

logger = logging.getLogger(__name__)


class VoiceManager:
    """
    Singleton voice manager.
    
    Manages voice profiles across multiple TTS providers.
    Provides thread-safe voice discovery and selection.
    """

    def __init__(self, config: Optional[TTSConfig] = None):
        self.config = config or get_tts_config()
        self._voices: Dict[str, VoiceProfile] = {}
        self._initialized = False
        self._lock = asyncio.Lock()

    async def initialize(self) -> None:
        """Initialize voice manager and load available voices."""
        async with self._lock:
            if self._initialized:
                return

            logger.info("Initializing VoiceManager...")

            # Load voices based on configured provider
            if self.config.VOICE_PROVIDER == "edge":
                await self._load_edge_voices()
            elif self.config.VOICE_PROVIDER == "azure":
                await self._load_azure_voices()
            elif self.config.VOICE_PROVIDER == "elevenlabs":
                await self._load_elevenlabs_voices()
            elif self.config.VOICE_PROVIDER == "openai":
                await self._load_openai_voices()

            self._initialized = True
            logger.info(f"VoiceManager initialized with {len(self._voices)} voices")

    async def _load_edge_voices(self) -> None:
        """Load Microsoft Edge TTS voices."""
        try:
            import edge_tts

            voices_list = await edge_tts.list_voices()

            for voice in voices_list:
                # Parse voice data
                voice_id = voice["ShortName"]
                locale = voice["Locale"]
                gender = self._parse_gender(voice.get("Gender", "Female"))

                # Create voice profile
                profile = VoiceProfile(
                    voice_id=voice_id,
                    name=voice_id,
                    display_name=voice.get("FriendlyName", voice_id),
                    locale=locale,
                    gender=gender,
                    provider=VoiceProvider.EDGE,
                    supported_styles=self._parse_styles(voice.get("StyleList", [])),
                    sample_rate=24000,
                    is_neural=True,
                    description=f"Microsoft Edge Neural voice ({locale})",
                )

                self._voices[voice_id] = profile

            logger.info(f"Loaded {len(self._voices)} Edge TTS voices")

        except Exception as e:
            logger.error(f"Failed to load Edge TTS voices: {e}")
            # Load fallback voices
            await self._load_fallback_voices()

    async def _load_azure_voices(self) -> None:
        """Load Azure TTS voices (placeholder for future)."""
        logger.warning("Azure TTS not yet implemented, loading fallback voices")
        await self._load_fallback_voices()

    async def _load_elevenlabs_voices(self) -> None:
        """Load ElevenLabs voices (placeholder for future)."""
        logger.warning("ElevenLabs TTS not yet implemented, loading fallback voices")
        await self._load_fallback_voices()

    async def _load_openai_voices(self) -> None:
        """Load OpenAI TTS voices (placeholder for future)."""
        logger.warning("OpenAI TTS not yet implemented, loading fallback voices")
        await self._load_fallback_voices()

    async def _load_fallback_voices(self) -> None:
        """Load hardcoded fallback voices for Edge TTS."""
        fallback_voices = [
            VoiceProfile(
                voice_id="en-US-AriaNeural",
                name="en-US-AriaNeural",
                display_name="Aria (US English, Female)",
                locale="en-US",
                gender=VoiceGender.FEMALE,
                provider=VoiceProvider.EDGE,
                supported_styles=[
                    VoiceStyle.NEUTRAL,
                    VoiceStyle.CHEERFUL,
                    VoiceStyle.EMPATHETIC,
                    VoiceStyle.FRIENDLY,
                ],
                is_neural=True,
            ),
            VoiceProfile(
                voice_id="en-US-GuyNeural",
                name="en-US-GuyNeural",
                display_name="Guy (US English, Male)",
                locale="en-US",
                gender=VoiceGender.MALE,
                provider=VoiceProvider.EDGE,
                supported_styles=[VoiceStyle.NEUTRAL, VoiceStyle.PROFESSIONAL],
                is_neural=True,
            ),
            VoiceProfile(
                voice_id="en-US-JennyNeural",
                name="en-US-JennyNeural",
                display_name="Jenny (US English, Female)",
                locale="en-US",
                gender=VoiceGender.FEMALE,
                provider=VoiceProvider.EDGE,
                supported_styles=[VoiceStyle.NEUTRAL, VoiceStyle.FRIENDLY],
                is_neural=True,
            ),
            VoiceProfile(
                voice_id="en-GB-RyanNeural",
                name="en-GB-RyanNeural",
                display_name="Ryan (UK English, Male)",
                locale="en-GB",
                gender=VoiceGender.MALE,
                provider=VoiceProvider.EDGE,
                supported_styles=[VoiceStyle.NEUTRAL, VoiceStyle.PROFESSIONAL],
                is_neural=True,
            ),
            VoiceProfile(
                voice_id="en-GB-SoniaNeural",
                name="en-GB-SoniaNeural",
                display_name="Sonia (UK English, Female)",
                locale="en-GB",
                gender=VoiceGender.FEMALE,
                provider=VoiceProvider.EDGE,
                supported_styles=[VoiceStyle.NEUTRAL, VoiceStyle.CHEERFUL],
                is_neural=True,
            ),
        ]

        for voice in fallback_voices:
            self._voices[voice.voice_id] = voice

        logger.info(f"Loaded {len(fallback_voices)} fallback voices")

    def _parse_gender(self, gender_str: str) -> VoiceGender:
        """Parse gender string to enum."""
        gender_map = {
            "Female": VoiceGender.FEMALE,
            "Male": VoiceGender.MALE,
            "Neutral": VoiceGender.NEUTRAL,
        }
        return gender_map.get(gender_str, VoiceGender.NEUTRAL)

    def _parse_styles(self, style_list: List[str]) -> List[VoiceStyle]:
        """Parse style list to enums."""
        if not style_list:
            return [VoiceStyle.NEUTRAL]

        style_map = {
            "cheerful": VoiceStyle.CHEERFUL,
            "empathetic": VoiceStyle.EMPATHETIC,
            "friendly": VoiceStyle.FRIENDLY,
            "professional": VoiceStyle.PROFESSIONAL,
            "serious": VoiceStyle.SERIOUS,
            "calm": VoiceStyle.CALM,
            "excited": VoiceStyle.EXCITED,
        }

        styles = [VoiceStyle.NEUTRAL]
        for style_str in style_list:
            if style_str.lower() in style_map:
                styles.append(style_map[style_str.lower()])

        return styles

    async def get_voice(self, voice_name: str) -> VoiceProfile:
        """
        Get voice profile by name.
        
        Args:
            voice_name: Voice identifier
        
        Returns:
            VoiceProfile
        
        Raises:
            VoiceNotFoundError: If voice not found
        """
        if not self._initialized:
            await self.initialize()

        async with self._lock:
            if voice_name not in self._voices:
                raise VoiceNotFoundError(voice_name)
            return self._voices[voice_name]

    async def get_default_voice(self) -> VoiceProfile:
        """Get default voice from configuration."""
        return await self.get_voice(self.config.VOICE_NAME)

    async def list_voices(
        self,
        locale: Optional[str] = None,
        gender: Optional[VoiceGender] = None,
        provider: Optional[VoiceProvider] = None,
    ) -> List[VoiceProfile]:
        """
        List available voices with optional filters.
        
        Args:
            locale: Filter by locale (e.g., "en-US")
            gender: Filter by gender
            provider: Filter by provider
        
        Returns:
            List of VoiceProfile
        """
        if not self._initialized:
            await self.initialize()

        async with self._lock:
            voices = list(self._voices.values())

            # Apply filters
            if locale:
                voices = [v for v in voices if v.locale == locale]
            if gender:
                voices = [v for v in voices if v.gender == gender]
            if provider:
                voices = [v for v in voices if v.provider == provider]

            return voices

    async def search_voices(
        self,
        query: str,
        locale: Optional[str] = None,
    ) -> List[VoiceProfile]:
        """
        Search voices by name or display name.
        
        Args:
            query: Search query
            locale: Optional locale filter
        
        Returns:
            List of matching VoiceProfile
        """
        if not self._initialized:
            await self.initialize()

        query_lower = query.lower()
        voices = await self.list_voices(locale=locale)

        return [
            v
            for v in voices
            if query_lower in v.name.lower() or query_lower in v.display_name.lower()
        ]

    async def get_voices_by_locale(self, locale: str) -> List[VoiceProfile]:
        """Get all voices for a specific locale."""
        return await self.list_voices(locale=locale)

    async def get_voices_by_gender(self, gender: VoiceGender) -> List[VoiceProfile]:
        """Get all voices of a specific gender."""
        return await self.list_voices(gender=gender)

    async def voice_exists(self, voice_name: str) -> bool:
        """Check if voice exists."""
        if not self._initialized:
            await self.initialize()

        async with self._lock:
            return voice_name in self._voices

    async def reload_voices(self) -> None:
        """Reload voices from provider."""
        async with self._lock:
            self._voices.clear()
            self._initialized = False
        await self.initialize()

    def get_voice_count(self) -> int:
        """Get total number of loaded voices."""
        return len(self._voices)


# Global singleton instance
_voice_manager: Optional[VoiceManager] = None


def get_voice_manager() -> VoiceManager:
    """Get global voice manager singleton."""
    global _voice_manager
    if _voice_manager is None:
        _voice_manager = VoiceManager()
    return _voice_manager


def reset_voice_manager() -> None:
    """Reset voice manager (useful for testing)."""
    global _voice_manager
    _voice_manager = None
