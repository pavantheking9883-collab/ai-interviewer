"""
Thinking Audio Generator

Produces natural filler audio for LLM delays >500ms.

Supports:
  - "Let me think..."
  - Natural breathing sounds
  - Thinking pauses
  - Filler words
  - Background ambience
"""

from __future__ import annotations

import asyncio
import logging
import random
import time
from dataclasses import dataclass
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class FillerType(str, Enum):
    """Types of thinking audio."""
    
    PHRASE = "phrase"
    BREATHING = "breathing"
    PAUSE = "pause"
    AMBIENT = "ambient"


@dataclass
class FillerAudio:
    """Pre-generated filler audio."""
    
    filler_type: FillerType
    text: str
    audio_data: bytes
    duration_ms: float


class ThinkingAudioGenerator:
    """
    Generates natural-sounding filler audio for LLM delays.
    """
    
    # Filler phrases
    THINKING_PHRASES = [
        "Let me think about that.",
        "That's a great question.",
        "Let me consider that for a moment.",
        "Hmm, interesting.",
        "I see what you're saying.",
        "Let me think through this.",
        "That's worth considering.",
        "Let me pause for a second.",
    ]
    
    def __init__(self, tts_provider=None):
        """
        Initialize thinking audio generator.
        
        Args:
            tts_provider: TTS provider for generating audio
        """
        self._tts_provider = tts_provider
        self._filler_cache: dict[str, FillerAudio] = {}
        self._is_generating = False
        logger.info("ThinkingAudioGenerator initialized")
    
    def set_tts_provider(self, provider) -> None:
        """Set TTS provider."""
        self._tts_provider = provider
    
    async def generate_for_delay(
        self,
        delay_ms: float,
        emotion: str = "neutral",
    ) -> Optional[bytes]:
        """
        Generate appropriate thinking audio for given delay.
        
        Strategy:
          500-1000ms → Short phrase
          1000-2000ms → Phrase + pause
          2000ms+ → Multiple phrases with natural spacing
        
        Args:
            delay_ms: Expected delay in milliseconds
            emotion: Emotion style
        
        Returns:
            Audio bytes or None if generation failed
        """
        if delay_ms < 500:
            return None  # Too short, not needed
        
        try:
            if delay_ms < 1000:
                # Short phrase
                return await self._generate_short_thinking()
            
            elif delay_ms < 2000:
                # Phrase + pause
                return await self._generate_thinking_with_pause()
            
            else:
                # Multiple segments
                return await self._generate_extended_thinking()
        
        except Exception as e:
            logger.error(f"Failed to generate thinking audio: {e}")
            return None
    
    async def _generate_short_thinking(self) -> Optional[bytes]:
        """Generate short thinking phrase (<1 second)."""
        phrase = random.choice(self.THINKING_PHRASES[:3])
        
        cache_key = f"short_{phrase}"
        if cache_key in self._filler_cache:
            return self._filler_cache[cache_key].audio_data
        
        if self._tts_provider:
            try:
                audio = await self._tts_provider.synthesize(
                    text=phrase,
                    voice_id="default",
                    rate="+5%",  # Slightly faster thinking
                )
                
                self._filler_cache[cache_key] = FillerAudio(
                    filler_type=FillerType.PHRASE,
                    text=phrase,
                    audio_data=audio,
                    duration_ms=len(audio) / 32,
                )
                
                return audio
            except Exception as e:
                logger.error(f"TTS synthesis error: {e}")
        
        return None
    
    async def _generate_thinking_with_pause(self) -> Optional[bytes]:
        """Generate thinking phrase with pause."""
        phrase = random.choice(self.THINKING_PHRASES)
        
        segments = []
        
        # Generate phrase
        if self._tts_provider:
            try:
                phrase_audio = await self._tts_provider.synthesize(
                    text=phrase,
                    voice_id="default",
                )
                segments.append(phrase_audio)
            except Exception as e:
                logger.error(f"TTS error: {e}")
                return None
        
        # Add silence (pause)
        silence = self._generate_silence(400)  # 400ms pause
        segments.append(silence)
        
        # Combine
        combined = b''.join(segments)
        return combined
    
    async def _generate_extended_thinking(self) -> Optional[bytes]:
        """Generate extended thinking with multiple phrases."""
        segments = []
        
        # First phrase
        phrase1 = random.choice(self.THINKING_PHRASES[:4])
        
        if self._tts_provider:
            try:
                audio1 = await self._tts_provider.synthesize(
                    text=phrase1,
                    voice_id="default",
                )
                segments.append(audio1)
            except Exception as e:
                logger.error(f"TTS error: {e}")
                return None
        
        # Pause
        segments.append(self._generate_silence(600))
        
        # Breathing sound
        breathing = self._generate_breathing_sound()
        if breathing:
            segments.append(breathing)
        
        # Pause
        segments.append(self._generate_silence(400))
        
        # Second phrase
        phrase2 = random.choice(self.THINKING_PHRASES[4:])
        
        if self._tts_provider:
            try:
                audio2 = await self._tts_provider.synthesize(
                    text=phrase2,
                    voice_id="default",
                )
                segments.append(audio2)
            except Exception as e:
                logger.error(f"TTS error: {e}")
        
        # Final pause
        segments.append(self._generate_silence(300))
        
        combined = b''.join(segments)
        return combined
    
    def _generate_silence(self, duration_ms: float) -> bytes:
        """Generate silent audio (zeros)."""
        # 16-bit PCM, mono, 24kHz
        sample_rate = 24000
        num_samples = int(sample_rate * duration_ms / 1000)
        # 2 bytes per sample (16-bit)
        return b'\x00\x00' * num_samples
    
    def _generate_breathing_sound(self) -> Optional[bytes]:
        """Generate natural breathing sound."""
        try:
            # Generate simple breathing pattern
            # This is a placeholder - in production, would use pre-recorded audio
            duration_ms = 800
            sample_rate = 24000
            
            import wave
            import struct
            import io
            
            # Generate simple sinusoidal pattern for breathing
            num_samples = int(sample_rate * duration_ms / 1000)
            audio_data = io.BytesIO()
            
            for i in range(num_samples):
                # Sinusoidal wave with low frequency (breathing ~0.5Hz)
                frequency = 0.5
                amplitude = 1000
                sample = int(amplitude * 0.1 * (i / sample_rate) % 1)
                audio_data.write(struct.pack('<h', sample))
            
            return audio_data.getvalue()
        
        except Exception as e:
            logger.error(f"Breathing generation error: {e}")
            return None
    
    async def pregenerate_filler_audio(self) -> dict:
        """Pre-generate all common filler audio."""
        if self._is_generating or not self._tts_provider:
            return {}
        
        self._is_generating = True
        stats = {"generated": 0, "failed": 0}
        
        try:
            for phrase in self.THINKING_PHRASES:
                try:
                    audio = await self._tts_provider.synthesize(
                        text=phrase,
                        voice_id="default",
                    )
                    
                    self._filler_cache[f"phrase_{phrase}"] = FillerAudio(
                        filler_type=FillerType.PHRASE,
                        text=phrase,
                        audio_data=audio,
                        duration_ms=len(audio) / 32,
                    )
                    
                    stats["generated"] += 1
                
                except Exception as e:
                    logger.error(f"Failed to generate filler audio: {e}")
                    stats["failed"] += 1
            
            logger.info(
                f"Pre-generated filler audio: "
                f"{stats['generated']} phrases, {stats['failed']} failures"
            )
        
        finally:
            self._is_generating = False
        
        return stats
    
    def get_cache_stats(self) -> dict:
        """Get cache statistics."""
        return {
            "cached_fillers": len(self._filler_cache),
            "total_phrases": len(self.THINKING_PHRASES),
            "generation_in_progress": self._is_generating,
        }


# Global generator singleton
_thinking_audio_generator: Optional[ThinkingAudioGenerator] = None


def get_thinking_audio_generator() -> ThinkingAudioGenerator:
    """Get global thinking audio generator singleton."""
    global _thinking_audio_generator
    if _thinking_audio_generator is None:
        _thinking_audio_generator = ThinkingAudioGenerator()
    return _thinking_audio_generator
