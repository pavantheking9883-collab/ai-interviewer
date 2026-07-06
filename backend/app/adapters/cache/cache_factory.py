"""
Cache provider factory.

Selects and constructs the appropriate CacheProvider implementation
based on Settings. This is the ONLY place that knows about concrete
cache adapters — all other code depends on the CacheProvider port.

Phase 2: InMemory adapter (no Redis required for DB foundation).
Phase 3: Redis adapter fully implemented.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from app.ports.cache_provider import CacheProvider

if TYPE_CHECKING:
    from app.config import Settings


def create_cache_provider(settings: "Settings") -> CacheProvider:
    """
    Instantiate and return the configured CacheProvider.

    Selection logic:
    - ENVIRONMENT == "test"  → InMemoryCacheAdapter (fast, no external deps)
    - ENVIRONMENT == "dev"   → InMemoryCacheAdapter (Phase 2; Redis in Phase 3)
    - staging / production   → RedisCacheAdapter (Phase 3+)
    """
    env = settings.ENVIRONMENT

    if env in ("test", "dev", "development"):
        from app.adapters.cache.inmemory_adapter import InMemoryCacheAdapter
        return InMemoryCacheAdapter()

    # Phase 3+: use Redis for staging and production
    from app.adapters.cache.redis_adapter import RedisCacheAdapter
    return RedisCacheAdapter(
        redis_url=settings.REDIS_URL,
        max_connections=settings.REDIS_MAX_CONNECTIONS,
    )
