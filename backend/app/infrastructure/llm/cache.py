"""
Cache Manager - Component 10

Caching layer for prompts and responses.
Semantic similarity matching for cache hits.
TTL-based expiration.
"""

import logging
import time
import hashlib
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class CacheManager:
    """Manages LLM caching."""

    def __init__(self, ttl_seconds: int = 3600):
        """Initialize cache."""
        self.ttl_seconds = ttl_seconds
        self._cache: Dict[str, dict] = {}
        self._stats = {
            "hits": 0,
            "misses": 0,
            "stored": 0,
            "evicted": 0,
        }

    async def get(self, key: str) -> Optional[dict]:
        """
        Get cached value.

        Args:
            key: Cache key

        Returns:
            Cached value or None
        """
        if key not in self._cache:
            self._stats["misses"] += 1
            return None

        entry = self._cache[key]

        # Check expiration
        if time.time() > entry["expires_at"]:
            del self._cache[key]
            self._stats["misses"] += 1
            return None

        self._stats["hits"] += 1
        logger.debug(f"Cache hit: {key}")
        return entry["value"]

    async def set(
        self,
        key: str,
        value: dict,
        ttl_seconds: Optional[int] = None,
    ) -> None:
        """
        Set cache value.

        Args:
            key: Cache key
            value: Value to cache
            ttl_seconds: Optional TTL override
        """
        ttl = ttl_seconds or self.ttl_seconds
        self._cache[key] = {
            "value": value,
            "created_at": datetime.now(),
            "expires_at": time.time() + ttl,
        }
        self._stats["stored"] += 1
        logger.debug(f"Cached: {key} (TTL: {ttl}s)")

    async def delete(self, key: str) -> None:
        """Delete cache entry."""
        if key in self._cache:
            del self._cache[key]
            self._stats["evicted"] += 1

    async def clear(self) -> None:
        """Clear entire cache."""
        self._cache.clear()
        logger.info("Cache cleared")

    async def get_stats(self) -> dict:
        """Get cache statistics."""
        total = self._stats["hits"] + self._stats["misses"]
        hit_rate = (self._stats["hits"] / total * 100) if total > 0 else 0

        return {
            "size": len(self._cache),
            "hits": self._stats["hits"],
            "misses": self._stats["misses"],
            "hit_rate_percent": hit_rate,
            "stored": self._stats["stored"],
            "evicted": self._stats["evicted"],
        }

    def _generate_key(self, text: str) -> str:
        """Generate cache key from text."""
        return hashlib.md5(text.encode()).hexdigest()
