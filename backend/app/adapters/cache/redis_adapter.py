"""Redis cache adapter — stub. Full implementation: Phase 3."""
from __future__ import annotations

import json
from typing import Any, Optional

from app.ports.cache_provider import CacheProvider


class RedisCacheAdapter(CacheProvider):
    """
    Redis 7 cache adapter using the redis-py async client.
    Connection pool created once at startup.
    All operations are async and non-blocking.
    """

    def __init__(self, redis_url: str, max_connections: int = 50) -> None:
        self._url = redis_url
        self._max_connections = max_connections
        # Phase 3: self._client = redis.asyncio.from_url(redis_url, ...)

    async def get(self, key: str) -> Optional[str]:
        raise NotImplementedError("RedisCacheAdapter — implemented in Phase 3")

    async def get_json(self, key: str) -> Optional[Any]:
        raise NotImplementedError("RedisCacheAdapter — implemented in Phase 3")

    async def set(self, key: str, value: str, ttl_seconds: Optional[int] = None) -> None:
        raise NotImplementedError("RedisCacheAdapter — implemented in Phase 3")

    async def set_json(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        raise NotImplementedError("RedisCacheAdapter — implemented in Phase 3")

    async def delete(self, key: str) -> None:
        raise NotImplementedError("RedisCacheAdapter — implemented in Phase 3")

    async def invalidate_prefix(self, prefix: str) -> int:
        raise NotImplementedError("RedisCacheAdapter — implemented in Phase 3")

    async def exists(self, key: str) -> bool:
        raise NotImplementedError("RedisCacheAdapter — implemented in Phase 3")

    async def expire(self, key: str, ttl_seconds: int) -> None:
        raise NotImplementedError("RedisCacheAdapter — implemented in Phase 3")

    async def increment(self, key: str, amount: int = 1) -> int:
        raise NotImplementedError("RedisCacheAdapter — implemented in Phase 3")

    async def list_push(self, key: str, value: str, max_length: Optional[int] = None) -> None:
        raise NotImplementedError("RedisCacheAdapter — implemented in Phase 3")

    async def list_get_all(self, key: str) -> list[str]:
        raise NotImplementedError("RedisCacheAdapter — implemented in Phase 3")

    async def hash_set(self, key: str, mapping: dict[str, str]) -> None:
        raise NotImplementedError("RedisCacheAdapter — implemented in Phase 3")

    async def hash_get_all(self, key: str) -> dict[str, str]:
        raise NotImplementedError("RedisCacheAdapter — implemented in Phase 3")

    def get_provider_name(self) -> str:
        return "redis"
