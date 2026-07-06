"""
Redis connection manager.

Manages lifecycle: connect, disconnect, health checks, reconnect strategy.
"""

import asyncio
import json
from typing import Any, Optional

import redis.asyncio as redis
import structlog

from app.config import Settings

logger = structlog.get_logger(__name__)


class RedisClient:
    """
    Redis async client with connection pooling and lifecycle management.

    Features:
    - Async connection pool
    - Automatic reconnection
    - Health checks
    - Graceful shutdown
    - Connection state tracking
    """

    def __init__(self, settings: Settings):
        """Initialize Redis client (not connected yet)."""
        self.settings = settings
        self.client: Optional[redis.Redis] = None
        self._connected = False
        self._reconnect_attempts = 0
        self._max_reconnect_attempts = 5
        self._reconnect_delay = 1  # seconds

    async def connect(self) -> None:
        """Connect to Redis with retry logic."""
        attempt = 0
        while attempt < self._max_reconnect_attempts:
            try:
                self.client = redis.Redis.from_url(
                    self.settings.REDIS_URL,
                    encoding="utf-8",
                    decode_responses=True,
                    max_connections=self.settings.REDIS_MAX_CONNECTIONS,
                    socket_connect_timeout=5,
                    socket_keepalive=True,
                    socket_keepalive_inactivity_ms=30000,
                )

                # Test connection
                await self.client.ping()

                self._connected = True
                self._reconnect_attempts = 0
                logger.info(
                    "Redis connection established",
                    url=self.settings.REDIS_URL,
                    pool_size=self.settings.REDIS_MAX_CONNECTIONS,
                )
                return

            except Exception as e:
                attempt += 1
                self._reconnect_attempts = attempt
                logger.warning(
                    "Redis connection failed, retrying",
                    attempt=attempt,
                    max_attempts=self._max_reconnect_attempts,
                    error=str(e),
                )

                if attempt < self._max_reconnect_attempts:
                    await asyncio.sleep(self._reconnect_delay * attempt)
                else:
                    logger.error(
                        "Redis connection failed after max retries",
                        attempts=self._max_reconnect_attempts,
                    )
                    raise

    async def disconnect(self) -> None:
        """Disconnect from Redis gracefully."""
        if self.client:
            try:
                await self.client.close()
                self._connected = False
                logger.info("Redis connection closed")
            except Exception as e:
                logger.error("Error closing Redis connection", error=str(e))

    async def health_check(self) -> bool:
        """Check if Redis is healthy."""
        if not self.client:
            return False

        try:
            await self.client.ping()
            return True
        except Exception as e:
            logger.warning("Redis health check failed", error=str(e))
            return False

    @property
    def is_connected(self) -> bool:
        """Check connection status."""
        return self._connected and self.client is not None

    # ─────────────────────────────────────────────────────────────────────
    # Key-Value Operations
    # ─────────────────────────────────────────────────────────────────────

    async def get(self, key: str) -> Optional[str]:
        """Get value by key."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        return await self.client.get(key)

    async def set(
        self,
        key: str,
        value: str,
        ttl: Optional[int] = None,
    ) -> None:
        """Set value with optional TTL (seconds)."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        await self.client.set(key, value, ex=ttl)

    async def delete(self, key: str) -> int:
        """Delete key. Returns number of keys deleted."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        return await self.client.delete(key)

    async def exists(self, key: str) -> bool:
        """Check if key exists."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        return await self.client.exists(key) > 0

    async def expire(self, key: str, ttl: int) -> bool:
        """Set TTL on key (seconds)."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        return await self.client.expire(key, ttl)

    async def ttl(self, key: str) -> int:
        """Get remaining TTL for key (seconds)."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        return await self.client.ttl(key)

    # ─────────────────────────────────────────────────────────────────────
    # Hash Operations
    # ─────────────────────────────────────────────────────────────────────

    async def hset(
        self,
        key: str,
        field: str,
        value: str,
    ) -> None:
        """Set hash field."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        await self.client.hset(key, field, value)

    async def hget(self, key: str, field: str) -> Optional[str]:
        """Get hash field."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        return await self.client.hget(key, field)

    async def hgetall(self, key: str) -> dict:
        """Get all hash fields."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        return await self.client.hgetall(key) or {}

    async def hdel(self, key: str, field: str) -> int:
        """Delete hash field."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        return await self.client.hdel(key, field)

    # ─────────────────────────────────────────────────────────────────────
    # Set Operations
    # ─────────────────────────────────────────────────────────────────────

    async def sadd(self, key: str, member: str) -> int:
        """Add member to set."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        return await self.client.sadd(key, member)

    async def srem(self, key: str, member: str) -> int:
        """Remove member from set."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        return await self.client.srem(key, member)

    async def smembers(self, key: str) -> set:
        """Get all members of set."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        return await self.client.smembers(key)

    async def sismember(self, key: str, member: str) -> bool:
        """Check if member is in set."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        return await self.client.sismember(key, member)

    # ─────────────────────────────────────────────────────────────────────
    # JSON-like Operations (stored as strings)
    # ─────────────────────────────────────────────────────────────────────

    async def set_json(
        self,
        key: str,
        value: dict[str, Any],
        ttl: Optional[int] = None,
    ) -> None:
        """Store JSON object as string."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        json_str = json.dumps(value)
        await self.client.set(key, json_str, ex=ttl)

    async def get_json(self, key: str) -> Optional[dict]:
        """Retrieve JSON object from string."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        value = await self.client.get(key)
        if value:
            return json.loads(value)
        return None

    # ─────────────────────────────────────────────────────────────────────
    # Pub/Sub Operations
    # ─────────────────────────────────────────────────────────────────────

    async def publish(self, channel: str, message: str) -> int:
        """Publish message to channel. Returns subscribers count."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        return await self.client.publish(channel, message)

    async def subscribe(self, channel: str):
        """Subscribe to channel. Returns pubsub object."""
        if not self.client:
            raise RuntimeError("Redis not connected")
        pubsub = self.client.pubsub()
        await pubsub.subscribe(channel)
        return pubsub

    async def unsubscribe(self, pubsub, channel: str) -> None:
        """Unsubscribe from channel."""
        await pubsub.unsubscribe(channel)
        await pubsub.close()


# Global instance
_redis_client: Optional[RedisClient] = None


def get_redis_client(settings: Settings) -> RedisClient:
    """Get or create Redis client singleton."""
    global _redis_client
    if _redis_client is None:
        _redis_client = RedisClient(settings)
    return _redis_client
