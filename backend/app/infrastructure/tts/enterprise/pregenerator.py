"""
Pre-generated Audio Cache

Pre-generates common interview phrases before interview begins.
Enables zero-latency retrieval for frequently used sentences.

Common Phrases:
  - Greetings
  - Transitions
  - Encouragement
  - Acknowledgment
  - Closing
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import time
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class PreGeneratedAudio:
    """Pre-generated audio entry."""
    
    phrase_id: str
    text: str
    emotion: str
    persona: str
    audio_data: bytes
    duration_ms: float
    cached_at: float = field(default_factory=time.time)


class PregeneratorManager:
    """
    Manages pre-generation of common interview phrases.
    
    Provides zero-latency retrieval for frequently used audio.
    """
    
    # Common interview phrases
    COMMON_PHRASES = {
        "greeting": [
            "Hello, nice to meet you. Thanks for coming today.",
            "Welcome. Let's get started.",
            "Hi there, I'm excited to chat with you today.",
        ],
        "transition": [
            "Let's move on to the next question.",
            "Great, that makes sense. Here's another one.",
            "Okay, let me ask you something different.",
            "Now, let's talk about something else.",
        ],
        "encouragement": [
            "That's a good start.",
            "You're on the right track.",
            "Excellent thinking.",
            "I like how you're approaching this.",
            "That's a solid answer.",
        ],
        "acknowledgment": [
            "I understand.",
            "Got it.",
            "That makes sense.",
            "Thanks for explaining that.",
            "Good point.",
        ],
        "clarification": [
            "Can you elaborate on that?",
            "Can you walk me through your thinking?",
            "Help me understand your approach.",
            "What do you mean by that?",
        ],
        "challenge": [
            "How would you handle that scenario?",
            "What if we had a different constraint?",
            "Let's say we scaled this 10x, what would change?",
        ],
        "closing": [
            "Thank you so much for your time today.",
            "That wraps up our interview.",
            "We'll be in touch soon with next steps.",
            "Great conversation, thank you.",
        ],
    }
    
    def __init__(self, tts_provider=None):
        """
        Initialize pregenerator.
        
        Args:
            tts_provider: TTS provider for generation (optional, can be injected later)
        """
        self._tts_provider = tts_provider
        self._cache: dict[str, PreGeneratedAudio] = {}
        self._generation_queue: asyncio.Queue = asyncio.Queue()
        self._is_generating = False
        
        logger.info("PregeneratorManager initialized")
    
    def set_tts_provider(self, provider) -> None:
        """Set TTS provider for generation."""
        self._tts_provider = provider
    
    async def pregenerate_all(self) -> dict[str, int]:
        """
        Pre-generate all common phrases.
        
        Returns:
            Dictionary with generation statistics
        """
        if self._is_generating:
            logger.warning("Pre-generation already in progress")
            return {}
        
        self._is_generating = True
        start_time = time.time()
        stats = {
            "total_phrases": 0,
            "generated": 0,
            "failed": 0,
            "duration_ms": 0.0,
        }
        
        try:
            # Queue all phrases for generation
            for category, phrases in self.COMMON_PHRASES.items():
                for idx, phrase in enumerate(phrases):
                    phrase_id = f"{category}_{idx}"
                    await self._generation_queue.put((phrase_id, phrase, category))
                    stats["total_phrases"] += 1
            
            # Generate phrases concurrently
            generate_tasks = [
                self._generation_worker() 
                for _ in range(5)  # 5 concurrent generators
            ]
            
            await asyncio.gather(*generate_tasks, return_exceptions=True)
            
            stats["generated"] = len(self._cache)
            stats["failed"] = stats["total_phrases"] - stats["generated"]
            stats["duration_ms"] = (time.time() - start_time) * 1000
            
            logger.info(
                f"Pre-generation complete: {stats['generated']}/{stats['total_phrases']} "
                f"in {stats['duration_ms']:.1f}ms"
            )
        
        finally:
            self._is_generating = False
        
        return stats
    
    async def _generation_worker(self) -> None:
        """Worker for generating phrases."""
        while not self._generation_queue.empty():
            try:
                phrase_id, phrase, category = self._generation_queue.get_nowait()
                
                if self._tts_provider:
                    try:
                        # Synthesize audio
                        audio_data = await self._tts_provider.synthesize(
                            text=phrase,
                            voice_id="default",
                        )
                        
                        # Cache result
                        cached_audio = PreGeneratedAudio(
                            phrase_id=phrase_id,
                            text=phrase,
                            emotion="neutral",
                            persona="default",
                            audio_data=audio_data,
                            duration_ms=len(audio_data) / 32,  # Estimate
                        )
                        
                        self._cache[phrase_id] = cached_audio
                        
                    except Exception as e:
                        logger.error(f"Failed to generate {phrase_id}: {e}")
            
            except asyncio.QueueEmpty:
                break
    
    async def get_phrase(
        self,
        category: str,
        phrase_index: int = 0,
    ) -> Optional[PreGeneratedAudio]:
        """
        Get pre-generated phrase from cache.
        
        Args:
            category: Phrase category
            phrase_index: Index within category
        
        Returns:
            PreGeneratedAudio or None if not cached
        """
        phrase_id = f"{category}_{phrase_index}"
        
        if phrase_id not in self._cache:
            logger.debug(f"Pre-generated phrase not found: {phrase_id}")
            return None
        
        cached = self._cache[phrase_id]
        
        logger.debug(
            f"Retrieved pre-generated phrase: {phrase_id} "
            f"({len(cached.audio_data)} bytes, {cached.duration_ms:.1f}ms)"
        )
        
        return cached
    
    async def get_random_from_category(
        self,
        category: str,
    ) -> Optional[PreGeneratedAudio]:
        """Get random phrase from category."""
        phrases = self.COMMON_PHRASES.get(category, [])
        if not phrases:
            return None
        
        import random
        idx = random.randint(0, len(phrases) - 1)
        
        return await self.get_phrase(category, idx)
    
    def get_cache_stats(self) -> dict:
        """Get cache statistics."""
        total_bytes = sum(len(a.audio_data) for a in self._cache.values())
        avg_duration = (
            sum(a.duration_ms for a in self._cache.values()) / len(self._cache)
            if self._cache else 0
        )
        
        return {
            "cached_phrases": len(self._cache),
            "total_phrases": sum(len(p) for p in self.COMMON_PHRASES.values()),
            "cache_hit_rate": (len(self._cache) / sum(len(p) for p in self.COMMON_PHRASES.values())) * 100,
            "total_bytes": total_bytes,
            "avg_duration_ms": avg_duration,
            "generation_in_progress": self._is_generating,
        }
    
    async def clear_cache(self) -> None:
        """Clear pre-generated cache."""
        self._cache.clear()
        logger.info("Pre-generated cache cleared")


# Global pregenerator singleton
_pregenerator_manager: Optional[PregeneratorManager] = None


def get_pregenerator_manager() -> PregeneratorManager:
    """Get global pregenerator manager singleton."""
    global _pregenerator_manager
    if _pregenerator_manager is None:
        _pregenerator_manager = PregeneratorManager()
    return _pregenerator_manager
