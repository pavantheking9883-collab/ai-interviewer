"""
In-memory cache adapter — for development and unit tests ONLY.

Stores data in a plain Python dict. No persistence across restarts.
No TTL enforcement in this stub (implemented in Phase 3).
"""
from __future__ import annotations

import json
import time
from typing import Any, Optional

from app.ports.cache_provider import CacheProvider


class InMemoryCacheAdapter(CacheProvider):
    """Thread-safe in-memory cache for testing. No TTL in this scaffold stub."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[str, Optional[float]]] = {}  # key -> (value, expiry)

    def _is_expired(self, key: str) -> bool:
        if key not in self._store:
            return True
        _, expiry = self._store[key]
        return expiry is not None and time.monotonic() > expiry

    async def get(self, key: str) -> Optional[str]:
        if self._is_expired(key):
            self._store.pop(key, None)
            return None
        return self._store[key][0]

    async def get_json(self, key: str) -> Optional[Any]:
        raw = await self.get(key)
        return json.loads(raw) if raw is not None else None

    async def set(self, key: str, value: str, ttl_seconds: Optional[int] = None) -> None:
        expiry = time.monotonic() + ttl_seconds if ttl_seconds else None
        self._store[key] = (value, expiry)

    async def set_json(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        await self.set(key, json.dumps(value), ttl_seconds)

    async def delete(self, key: str) -> None:
        self._store.pop(key, None)

    async def invalidate_prefix(self, prefix: str) -> int:
        keys = [k for k in self._store if k.startswith(prefix)]
        for k in keys:
            del self._store[k]
        return len(keys)

    async def exists(self, key: str) -> bool:
        return not self._is_expired(key) and key in self._store

    async def expire(self, key: str, ttl_seconds: int) -> None:
        if key in self._store:
            val, _ = self._store[key]
            self._store[key] = (val, time.monotonic() + ttl_seconds)

    async def increment(self, key: str, amount: int = 1) -> int:
        current = int((await self.get(key)) or "0")
        new_val = current + amount
        await self.set(key, str(new_val))
        return new_val

    async def list_push(self, key: str, value: str, max_length: Optional[int] = None) -> None:
        raw = await self.get(key)
        items: list[str] = json.loads(raw) if raw else []
        items.append(value)
        if max_length:
            items = items[-max_length:]
        await self.set(key, json.dumps(items))

    async def list_get_all(self, key: str) -> list[str]:
        raw = await self.get(key)
        return json.loads(raw) if raw else []

    async def hash_set(self, key: str, mapping: dict[str, str]) -> None:
        raw = await self.get(key)
        data: dict[str, str] = json.loads(raw) if raw else {}
        data.update(mapping)
        await self.set(key, json.dumps(data))

    async def hash_get_all(self, key: str) -> dict[str, str]:
        raw = await self.get(key)
        return json.loads(raw) if raw else {}

    def get_provider_name(self) -> str:
        return "inmemory"
