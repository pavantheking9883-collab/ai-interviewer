"""
Multi-tier Redis Cache Architecture

Cache Strategy:
  L1 (Memory): In-process LRU cache (<1ms latency)
  L2 (Redis): Distributed cache (<10ms latency)
  L3 (Object Storage): S3/GCS fallback (<100ms latency)
  L4 (Regeneration): Re-synthesize if needed (<500ms latency)

Features:
  - TTL management
  - Compression (zstd)
  - Cache warming
  - Eviction statistics
  - Hit rate tracking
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
class CacheEntry:
    """Cache entry with metadata."""
    
    key: str
    data: bytes
    tier: str  # L1, L2, L3, L4
    ttl_seconds: int
    created_at: float = field(default_factory=time.time)
    accessed_at: float = field(default_factory=time.time)
    compressed: bool = False
    compression_ratio: float = 0.0


class MultiTierCache:
    """
    Multi-tier caching system for TTS audio.
    
    Implements L1-L4 cache hierarchy for optimal latency and storage.
    """
    
    def __init__(
        self,
        redis_client=None,
        s3_client=None,
        l1_max_items: int = 1000,
        l1_max_bytes: int = 100 * 1024 * 1024,  # 100MB
    ):
        """
        Initialize multi-tier cache.
        
        Args:
            redis_client: Redis client for L2 (optional)
            s3_client: S3 client for L3 (optional)
            l1_max_items: Max items in L1 memory cache
            l1_max_bytes: Max bytes in L1 memory cache
        """
        self.redis_client = redis_client
        self.s3_client = s3_client
        self.l1_max_items = l1_max_items
        self.l1_max_bytes = l1_max_bytes
        
        # L1 Memory cache
        self._l1_cache: dict[str, CacheEntry] = {}
        self._l1_bytes_used = 0
        
        # Metrics
        self._stats = {
            "l1_hits": 0,
            "l1_misses": 0,
            "l2_hits": 0,
            "l2_misses": 0,
            "l3_hits": 0,
            "l3_misses": 0,
            "l4_regenerations": 0,
        }
        
        logger.info(
            f"MultiTierCache initialized: "
            f"L1={l1_max_items} items/{l1_max_bytes / 1024 / 1024:.1f}MB"
        )
    
    async def get(self, key: str) -> Optional[bytes]:
        """
        Get value from cache, checking all tiers.
        
        Tries L1 → L2 → L3 → L4 in order.
        Promotes hit from lower tier to higher tier.
        
        Args:
            key: Cache key
        
        Returns:
            Cached data or None
        """
        # L1 check
        if key in self._l1_cache:
            entry = self._l1_cache[key]
            entry.accessed_at = time.time()
            self._stats["l1_hits"] += 1
            
            logger.debug(f"L1 cache hit: {key}")
            return entry.data
        
        self._stats["l1_misses"] += 1
        
        # L2 check (Redis)
        if self.redis_client:
            try:
                data = await self._get_from_redis(key)
                if data:
                    self._stats["l2_hits"] += 1
                    # Promote to L1
                    await self._put_l1(key, data, ttl_seconds=3600)
                    logger.debug(f"L2 cache hit: {key}")
                    return data
            except Exception as e:
                logger.error(f"L2 cache error: {e}")
            
            self._stats["l2_misses"] += 1
        
        # L3 check (Object Storage)
        if self.s3_client:
            try:
                data = await self._get_from_s3(key)
                if data:
                    self._stats["l3_hits"] += 1
                    # Promote to L1 and L2
                    await self._put_l1(key, data, ttl_seconds=3600)
                    await self._put_redis(key, data, ttl_seconds=86400)
                    logger.debug(f"L3 cache hit: {key}")
                    return data
            except Exception as e:
                logger.error(f"L3 cache error: {e}")
            
            self._stats["l3_misses"] += 1
        
        # L4: Not found in any cache
        logger.debug(f"Cache miss - regeneration needed: {key}")
        self._stats["l4_regenerations"] += 1
        
        return None
    
    async def put(
        self,
        key: str,
        data: bytes,
        ttl_seconds: int = 86400,
        tier: str = "all",
    ) -> None:
        """
        Put value into cache.
        
        Args:
            key: Cache key
            data: Data to cache
            ttl_seconds: Time to live in seconds
            tier: Which tier to cache to (L1, L2, L3, or all)
        """
        if tier in ["all", "L1"]:
            await self._put_l1(key, data, ttl_seconds)
        
        if tier in ["all", "L2"] and self.redis_client:
            try:
                await self._put_redis(key, data, ttl_seconds)
            except Exception as e:
                logger.error(f"L2 cache put error: {e}")
        
        if tier in ["all", "L3"] and self.s3_client:
            try:
                await self._put_s3(key, data, ttl_seconds)
            except Exception as e:
                logger.error(f"L3 cache put error: {e}")
    
    async def _put_l1(self, key: str, data: bytes, ttl_seconds: int) -> None:
        """Put in L1 memory cache."""
        entry = CacheEntry(
            key=key,
            data=data,
            tier="L1",
            ttl_seconds=ttl_seconds,
        )
        
        data_size = len(data)
        
        # Check capacity
        if self._l1_bytes_used + data_size > self.l1_max_bytes:
            await self._evict_l1()
        
        if len(self._l1_cache) >= self.l1_max_items:
            await self._evict_l1()
        
        self._l1_cache[key] = entry
        self._l1_bytes_used += data_size
        
        logger.debug(f"L1 cache put: {key} ({data_size} bytes)")
    
    async def _put_redis(self, key: str, data: bytes, ttl_seconds: int) -> None:
        """Put in L2 Redis cache."""
        if not self.redis_client:
            return
        
        # Compress data for Redis
        import zstandard as zstd
        cctx = zstd.ZstdCompressor()
        compressed = cctx.compress(data)
        compression_ratio = len(compressed) / len(data)
        
        # Store with TTL
        await self.redis_client.setex(
            key,
            ttl_seconds,
            compressed,
        )
        
        logger.debug(
            f"L2 cache put: {key} "
            f"({len(data)} → {len(compressed)} bytes, {compression_ratio:.2f})"
        )
    
    async def _put_s3(self, key: str, data: bytes, ttl_seconds: int) -> None:
        """Put in L3 S3 cache."""
        if not self.s3_client:
            return
        
        # Upload to S3 with TTL metadata
        bucket = "tts-audio-cache"
        await self.s3_client.put_object(
            Bucket=bucket,
            Key=key,
            Body=data,
            Metadata={
                "ttl": str(ttl_seconds),
                "created_at": str(time.time()),
            },
        )
        
        logger.debug(f"L3 cache put: s3://{bucket}/{key} ({len(data)} bytes)")
    
    async def _get_from_redis(self, key: str) -> Optional[bytes]:
        """Get from Redis with decompression."""
        if not self.redis_client:
            return None
        
        try:
            compressed = await self.redis_client.get(key)
            if compressed:
                import zstandard as zstd
                dctx = zstd.ZstdDecompressor()
                data = dctx.decompress(compressed)
                return data
        except Exception as e:
            logger.error(f"Redis get error: {e}")
        
        return None
    
    async def _get_from_s3(self, key: str) -> Optional[bytes]:
        """Get from S3."""
        if not self.s3_client:
            return None
        
        try:
            bucket = "tts-audio-cache"
            response = await self.s3_client.get_object(
                Bucket=bucket,
                Key=key,
            )
            data = await response['Body'].read()
            return data
        except Exception as e:
            logger.error(f"S3 get error: {e}")
        
        return None
    
    async def _evict_l1(self) -> None:
        """Evict least recently used item from L1."""
        if not self._l1_cache:
            return
        
        # Find LRU entry
        lru_key = min(
            self._l1_cache.keys(),
            key=lambda k: self._l1_cache[k].accessed_at,
        )
        
        entry = self._l1_cache.pop(lru_key)
        self._l1_bytes_used -= len(entry.data)
        
        logger.debug(f"L1 cache evicted (LRU): {lru_key}")
    
    async def warm_cache(self, phrases: list[tuple[str, bytes]]) -> dict:
        """
        Warm up cache with common phrases.
        
        Args:
            phrases: List of (key, data) tuples
        
        Returns:
            Warming statistics
        """
        start_time = time.time()
        stats = {
            "total": len(phrases),
            "cached": 0,
            "duration_ms": 0.0,
        }
        
        for key, data in phrases:
            try:
                await self.put(key, data, ttl_seconds=86400, tier="all")
                stats["cached"] += 1
            except Exception as e:
                logger.error(f"Cache warming error for {key}: {e}")
        
        stats["duration_ms"] = (time.time() - start_time) * 1000
        
        logger.info(
            f"Cache warming complete: {stats['cached']}/{stats['total']} "
            f"in {stats['duration_ms']:.1f}ms"
        )
        
        return stats
    
    def get_stats(self) -> dict:
        """Get cache statistics."""
        l1_hit_rate = (
            self._stats["l1_hits"] / (self._stats["l1_hits"] + self._stats["l1_misses"])
            if (self._stats["l1_hits"] + self._stats["l1_misses"]) > 0 else 0
        )
        
        return {
            "l1_items": len(self._l1_cache),
            "l1_bytes_used": self._l1_bytes_used,
            "l1_bytes_max": self.l1_max_bytes,
            "l1_utilization": self._l1_bytes_used / self.l1_max_bytes * 100,
            "l1_hit_rate": l1_hit_rate * 100,
            "hits": self._stats["l1_hits"] + self._stats["l2_hits"] + self._stats["l3_hits"],
            "misses": self._stats["l1_misses"] + self._stats["l2_misses"] + self._stats["l3_misses"],
            "regenerations": self._stats["l4_regenerations"],
        }


# Global cache singleton
_multi_tier_cache: Optional[MultiTierCache] = None


def get_multi_tier_cache() -> MultiTierCache:
    """Get global multi-tier cache singleton."""
    global _multi_tier_cache
    if _multi_tier_cache is None:
        _multi_tier_cache = MultiTierCache()
    return _multi_tier_cache
