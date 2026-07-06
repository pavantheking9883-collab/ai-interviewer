"""
Audio Cache - Component 7

LRU cache implementation for synthesized audio.
Reduces synthesis requests and improves response time.

Features:
  - LRU eviction policy
  - TTL-based expiration
  - Hash-based key generation
  - Hit ratio tracking
  - Eviction statistics
  - Size limits
  - Thread-safe operations
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from .config import TTSConfig, get_tts_config
from .models import AudioFormat

logger = logging.getLogger(__name__)


@dataclass
class CachedAudio:
    """Cached audio entry."""

    key: str
    audio_data: bytes
    format: AudioFormat
    size_bytes: int
    text_hash: str
    voice_name: str
    created_at: float = field(default_factory=time.time)
    last_accessed: float = field(default_factory=time.time)
    access_count: int = 0
    ttl: int = 3600

    def is_expired(self) -> bool:
        """Check if cache entry has expired."""
        return time.time() - self.created_at > self.ttl

    def touch(self) -> None:
        """Update last accessed time and increment access count."""
        self.last_accessed = time.time()
        self.access_count += 1


class AudioCache:
    """
    LRU cache for synthesized audio.
    
    Stores audio data with TTL-based expiration and LRU eviction.
    Thread-safe for concurrent access.
    """

    def __init__(self, config: Optional[TTSConfig] = None):
        self.config = config or get_tts_config()
        
        # Cache storage (OrderedDict for LRU)
        self._cache: OrderedDict[str, CachedAudio] = OrderedDict()
        
        # Statistics
        self._hits = 0
        self._misses = 0
        self._evictions = 0
        self._size_bytes = 0
        
        # Limits
        self._max_size_bytes = self.config.CACHE_SIZE * 1024 * 1024  # Convert MB to bytes
        self._ttl = self.config.CACHE_TTL
        
        # Thread safety
        self._lock = asyncio.Lock()
        
        # Background cleanup task
        self._cleanup_task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        """Start cache and background cleanup."""
        if self.config.CACHE_ENABLED:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            logger.info(f"AudioCache started (max size: {self.config.CACHE_SIZE}MB, TTL: {self._ttl}s)")

    async def stop(self) -> None:
        """Stop cache and cleanup."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        
        async with self._lock:
            self._cache.clear()
            self._size_bytes = 0
        
        logger.info("AudioCache stopped")

    def _generate_key(
        self,
        text: str,
        voice_name: str,
        rate: str,
        pitch: str,
        volume: str,
    ) -> str:
        """
        Generate cache key from parameters.
        
        Args:
            text: Text to synthesize
            voice_name: Voice identifier
            rate: Speaking rate
            pitch: Pitch adjustment
            volume: Volume level
        
        Returns:
            Cache key (SHA256 hash)
        """
        # Combine all parameters
        key_data = f"{text}|{voice_name}|{rate}|{pitch}|{volume}"
        
        # Generate SHA256 hash
        hash_obj = hashlib.sha256(key_data.encode())
        return hash_obj.hexdigest()

    async def get(
        self,
        text: str,
        voice_name: str,
        rate: str,
        pitch: str,
        volume: str,
    ) -> Optional[bytes]:
        """
        Get cached audio if available.
        
        Args:
            text: Text to synthesize
            voice_name: Voice identifier
            rate: Speaking rate
            pitch: Pitch adjustment
            volume: Volume level
        
        Returns:
            Cached audio data or None if not found
        """
        if not self.config.CACHE_ENABLED:
            return None

        key = self._generate_key(text, voice_name, rate, pitch, volume)

        async with self._lock:
            if key in self._cache:
                entry = self._cache[key]
                
                # Check expiration
                if entry.is_expired():
                    logger.debug(f"Cache entry expired: {key[:16]}...")
                    del self._cache[key]
                    self._size_bytes -= entry.size_bytes
                    self._misses += 1
                    return None
                
                # Move to end (most recently used)
                self._cache.move_to_end(key)
                entry.touch()
                
                self._hits += 1
                logger.debug(f"Cache HIT: {key[:16]}... (age: {time.time() - entry.created_at:.1f}s)")
                return entry.audio_data
            
            self._misses += 1
            logger.debug(f"Cache MISS: {key[:16]}...")
            return None

    async def put(
        self,
        text: str,
        voice_name: str,
        rate: str,
        pitch: str,
        volume: str,
        audio_data: bytes,
        audio_format: AudioFormat,
    ) -> None:
        """
        Store audio in cache.
        
        Args:
            text: Original text
            voice_name: Voice identifier
            rate: Speaking rate
            pitch: Pitch adjustment
            volume: Volume level
            audio_data: Audio bytes to cache
            audio_format: Audio format
        """
        if not self.config.CACHE_ENABLED:
            return

        key = self._generate_key(text, voice_name, rate, pitch, volume)
        size = len(audio_data)

        async with self._lock:
            # Check if we need to evict entries
            while self._size_bytes + size > self._max_size_bytes and self._cache:
                # Remove least recently used
                lru_key, lru_entry = self._cache.popitem(last=False)
                self._size_bytes -= lru_entry.size_bytes
                self._evictions += 1
                logger.debug(f"Evicted LRU entry: {lru_key[:16]}...")

            # Store new entry
            text_hash = hashlib.sha256(text.encode()).hexdigest()
            entry = CachedAudio(
                key=key,
                audio_data=audio_data,
                format=audio_format,
                size_bytes=size,
                text_hash=text_hash,
                voice_name=voice_name,
                ttl=self._ttl,
            )
            
            self._cache[key] = entry
            self._size_bytes += size
            
            logger.debug(f"Cache PUT: {key[:16]}... ({size} bytes)")

    async def invalidate(self, text: str, voice_name: str, rate: str, pitch: str, volume: str) -> bool:
        """
        Invalidate specific cache entry.
        
        Returns:
            True if entry was removed
        """
        key = self._generate_key(text, voice_name, rate, pitch, volume)
        
        async with self._lock:
            if key in self._cache:
                entry = self._cache.pop(key)
                self._size_bytes -= entry.size_bytes
                logger.debug(f"Invalidated cache entry: {key[:16]}...")
                return True
            return False

    async def clear(self) -> None:
        """Clear all cache entries."""
        async with self._lock:
            self._cache.clear()
            self._size_bytes = 0
            logger.info("Cache cleared")

    async def _cleanup_loop(self) -> None:
        """Background task to cleanup expired entries."""
        while True:
            try:
                await asyncio.sleep(60)  # Run every minute
                await self._cleanup_expired()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Cache cleanup error: {e}")

    async def _cleanup_expired(self) -> None:
        """Remove expired cache entries."""
        async with self._lock:
            expired_keys = [
                key for key, entry in self._cache.items()
                if entry.is_expired()
            ]
            
            for key in expired_keys:
                entry = self._cache.pop(key)
                self._size_bytes -= entry.size_bytes
                logger.debug(f"Removed expired entry: {key[:16]}...")
            
            if expired_keys:
                logger.info(f"Cleaned up {len(expired_keys)} expired cache entries")

    def get_stats(self) -> dict:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache stats
        """
        total_requests = self._hits + self._misses
        hit_rate = (self._hits / total_requests * 100) if total_requests > 0 else 0.0
        
        return {
            "enabled": self.config.CACHE_ENABLED,
            "entries": len(self._cache),
            "size_mb": round(self._size_bytes / 1024 / 1024, 2),
            "max_size_mb": self.config.CACHE_SIZE,
            "utilization": round((self._size_bytes / self._max_size_bytes) * 100, 1) if self._max_size_bytes > 0 else 0.0,
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": round(hit_rate, 1),
            "evictions": self._evictions,
            "ttl_seconds": self._ttl,
        }

    async def get_detailed_stats(self) -> dict:
        """Get detailed cache statistics including entry information."""
        stats = self.get_stats()
        
        async with self._lock:
            entries_info = []
            for key, entry in self._cache.items():
                age = time.time() - entry.created_at
                entries_info.append({
                    "key": key[:16] + "...",
                    "voice": entry.voice_name,
                    "size_kb": round(entry.size_bytes / 1024, 2),
                    "age_seconds": round(age, 1),
                    "access_count": entry.access_count,
                    "expired": entry.is_expired(),
                })
            
            stats["entries_detail"] = entries_info[:10]  # Top 10 entries
        
        return stats


# Global cache singleton
_audio_cache: Optional[AudioCache] = None


def get_audio_cache() -> AudioCache:
    """Get global audio cache singleton."""
    global _audio_cache
    if _audio_cache is None:
        _audio_cache = AudioCache()
    return _audio_cache


def reset_audio_cache() -> None:
    """Reset audio cache (useful for testing)."""
    global _audio_cache
    _audio_cache = None
