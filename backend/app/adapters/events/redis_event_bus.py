"""
Redis Pub/Sub event bus adapter — stub.

Full implementation: Phase 9+ (when Redis is fully wired).
"""
from __future__ import annotations

import logging

from app.ports.event_bus import EventBus, EventHandler
from app.shared.events import DomainEvent

logger = logging.getLogger(__name__)


class RedisEventBusAdapter(EventBus):
    """
    Redis Pub/Sub event bus for multi-process deployments.

    Phase 9+: Implement using redis.asyncio.client.PubSub.
    """

    def __init__(self, redis_url: str) -> None:
        self._redis_url = redis_url
        # Phase 9+: self._redis = redis.asyncio.from_url(redis_url)

    async def publish(self, channel: str, event: DomainEvent) -> None:
        raise NotImplementedError("RedisEventBusAdapter — implemented in Phase 9")

    async def subscribe(self, channel: str, handler: EventHandler) -> str:
        raise NotImplementedError("RedisEventBusAdapter — implemented in Phase 9")

    async def unsubscribe(self, subscription_id: str) -> None:
        raise NotImplementedError("RedisEventBusAdapter — implemented in Phase 9")

    async def close(self) -> None:
        raise NotImplementedError("RedisEventBusAdapter — implemented in Phase 9")
