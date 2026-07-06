"""
Cache Provider port.

Abstracts the Redis-backed cache used for:
  - Session state (OrchestratorState)
  - Conversation memory (ConversationTurn list)
  - Evaluation + Emotion latest results
  - Token blacklist
  - Rate limiting counters

Performance budget: all cache operations ≤ 5 ms (Redis sub-ms in practice).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional


class CacheProvider(ABC):
    """Abstract interface for the distributed cache."""

    @abstractmethod
    async def get(self, key: str) -> Optional[str]:
        """
        Get a string value by key.

        Returns:
            The stored string, or None if the key does not exist.
        """
        raise NotImplementedError

    @abstractmethod
    async def get_json(self, key: str) -> Optional[Any]:
        """Deserialize a JSON-encoded value. Returns None if not found."""
        raise NotImplementedError

    @abstractmethod
    async def set(
        self,
        key: str,
        value: str,
        ttl_seconds: Optional[int] = None,
    ) -> None:
        """
        Set a string value with optional TTL.

        Args:
            key:         Cache key.
            value:       String value to store.
            ttl_seconds: Expiry in seconds. None = no expiry.
        """
        raise NotImplementedError

    @abstractmethod
    async def set_json(
        self,
        key: str,
        value: Any,
        ttl_seconds: Optional[int] = None,
    ) -> None:
        """Serialize value as JSON and store it."""
        raise NotImplementedError

    @abstractmethod
    async def delete(self, key: str) -> None:
        """Delete a key. No-op if key does not exist."""
        raise NotImplementedError

    @abstractmethod
    async def invalidate_prefix(self, prefix: str) -> int:
        """
        Delete all keys matching a prefix pattern.

        Returns:
            Number of keys deleted.
        """
        raise NotImplementedError

    @abstractmethod
    async def exists(self, key: str) -> bool:
        """Return True if the key exists in cache."""
        raise NotImplementedError

    @abstractmethod
    async def expire(self, key: str, ttl_seconds: int) -> None:
        """Reset the TTL on an existing key."""
        raise NotImplementedError

    @abstractmethod
    async def increment(self, key: str, amount: int = 1) -> int:
        """Atomically increment an integer counter. Creates key if missing."""
        raise NotImplementedError

    @abstractmethod
    async def list_push(self, key: str, value: str, max_length: Optional[int] = None) -> None:
        """
        Append a value to the right of a list.

        Args:
            key:        List key.
            value:      String value to append.
            max_length: If set, trim list to this length after push (LTRIM).
        """
        raise NotImplementedError

    @abstractmethod
    async def list_get_all(self, key: str) -> list[str]:
        """Return all elements in a list (LRANGE 0 -1)."""
        raise NotImplementedError

    @abstractmethod
    async def hash_set(self, key: str, mapping: dict[str, str]) -> None:
        """Set multiple fields in a hash (HSET)."""
        raise NotImplementedError

    @abstractmethod
    async def hash_get_all(self, key: str) -> dict[str, str]:
        """Return all fields and values from a hash (HGETALL)."""
        raise NotImplementedError

    @abstractmethod
    def get_provider_name(self) -> str:
        """Return provider identifier, e.g. 'redis' or 'inmemory'."""
        raise NotImplementedError
