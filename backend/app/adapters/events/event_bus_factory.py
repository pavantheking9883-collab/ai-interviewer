"""
Event bus factory.

Selects and constructs the appropriate EventBus implementation based on
Settings. This is the ONLY place that imports concrete event bus adapters.

Phase 2: InMemory bus (sufficient for DB foundation — no pub/sub needed).
Phase 9: Redis Pub/Sub bus for multi-process real-time event delivery.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from app.ports.event_bus import EventBus

if TYPE_CHECKING:
    from app.config import Settings


def create_event_bus(settings: "Settings") -> EventBus:
    """
    Instantiate and return the configured EventBus.

    Selection:
    - ENVIRONMENT == "test"        → InMemoryEventBusAdapter
    - ENVIRONMENT == "dev"         → InMemoryEventBusAdapter
    - staging / production         → InMemoryEventBusAdapter (Phase 2)
                                     RedisEventBusAdapter (Phase 9+)
    """
    env = settings.ENVIRONMENT

    # Phase 9+: uncomment to enable Redis Pub/Sub in staging/production
    # if env in ("staging", "production"):
    #     from app.adapters.events.redis_event_bus import RedisEventBusAdapter
    #     return RedisEventBusAdapter(redis_url=settings.REDIS_URL)

    from app.adapters.events.inmemory_event_bus import InMemoryEventBusAdapter
    return InMemoryEventBusAdapter()
