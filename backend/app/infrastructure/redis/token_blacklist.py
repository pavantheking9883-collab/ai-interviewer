"""
JWT token blacklist for logout and revocation.

Stores revoked tokens that should be rejected on next request.
"""

import structlog

from app.infrastructure.redis.client import RedisClient

logger = structlog.get_logger(__name__)


class TokenBlacklist:
    """
    Distributed token blacklist using Redis.

    Stores revoked JWT tokens with TTL equal to token expiration.
    When token expires, it's automatically removed from Redis.
    """

    def __init__(self, redis: RedisClient):
        """Initialize token blacklist."""
        self.redis = redis
        self._prefix = "blacklist:token:"

    def _key(self, token: str) -> str:
        """Get Redis key for token."""
        return f"{self._prefix}{token[:20]}"  # Use token prefix for key

    async def add(self, token: str, ttl_seconds: int) -> bool:
        """
        Add token to blacklist.

        Args:
            token: JWT token to blacklist
            ttl_seconds: Time until token expires (in seconds)
        """
        try:
            await self.redis.set(self._key(token), "revoked", ttl=ttl_seconds)
            logger.info(
                "Token added to blacklist",
                ttl_seconds=ttl_seconds,
            )
            return True
        except Exception as e:
            logger.error("Failed to blacklist token", error=str(e))
            return False

    async def is_blacklisted(self, token: str) -> bool:
        """Check if token is blacklisted."""
        try:
            exists = await self.redis.exists(self._key(token))
            return exists
        except Exception as e:
            logger.error("Error checking token blacklist", error=str(e))
            # Fail open: if Redis is down, don't reject token
            return False

    async def remove(self, token: str) -> bool:
        """Remove token from blacklist (for testing)."""
        try:
            await self.redis.delete(self._key(token))
            return True
        except Exception as e:
            logger.error("Failed to remove token from blacklist", error=str(e))
            return False

    async def clear(self) -> int:
        """Clear all blacklisted tokens (for testing)."""
        # Note: This is inefficient for production. Use SCAN for large datasets.
        # For now, returns 0 (not implemented).
        # TODO: Implement with SCAN command
        return 0
