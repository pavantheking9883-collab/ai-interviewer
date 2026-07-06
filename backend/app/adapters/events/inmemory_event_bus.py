"""
In-memory event bus adapter.

Used in development and testing. Events are dispatched within the same
process; no Redis Pub/Sub required.

Full Redis-backed implementation: Phase 9+.
"""
from __future__ import annotations

import asyncio
import logging
import uuid
from collections import defaultdict
from typing import Callable, Awaitable

from app.ports.event_bus import EventBus, EventHandler
from app.shared.events import DomainEvent

logger = logging.getLogger(__name__)


class InMemoryEventBusAdapter(EventBus):
    """
    In-process event bus backed by asyncio.

    Thread-safe for single-process asyncio event loops.
    Not suitable for multi-process / multi-worker deployments
    (use Redis Pub/Sub adapter for those — Phase 9+).
    """

    def __init__(self) -> None:
        # channel → {subscription_id: handler}
        self._subscribers: dict[str, dict[str, EventHandler]] = defaultdict(dict)

    async def publish(self, channel: str, event: DomainEvent) -> None:
        """
        Deliver event to all handlers subscribed to ``channel``.

        Each handler is scheduled as a separate asyncio task so that a
        slow or failing handler does not block the publisher.
        """
        handlers = dict(self._subscribers.get(channel, {}))
        if not handlers:
            logger.debug("event_bus: no subscribers on channel=%s event=%s",
                         channel, type(event).__name__)
            return

        logger.debug("event_bus: publish channel=%s event=%s subscribers=%d",
                     channel, type(event).__name__, len(handlers))

        for sub_id, handler in handlers.items():
            asyncio.create_task(
                self._safe_dispatch(sub_id, handler, event)
            )

    async def _safe_dispatch(
        self,
        sub_id: str,
        handler: EventHandler,
        event: DomainEvent,
    ) -> None:
        """Call handler and swallow exceptions so one bad handler can't crash others."""
        try:
            await handler(event)
        except Exception as exc:
            logger.error(
                "event_bus: handler error sub_id=%s event=%s: %s",
                sub_id, type(event).__name__, exc,
                exc_info=True,
            )

    async def subscribe(self, channel: str, handler: EventHandler) -> str:
        """Register a handler for a channel. Returns subscription ID."""
        sub_id = str(uuid.uuid4())
        self._subscribers[channel][sub_id] = handler
        logger.debug("event_bus: subscribe channel=%s sub_id=%s", channel, sub_id)
        return sub_id

    async def unsubscribe(self, subscription_id: str) -> None:
        """Remove a subscription by ID."""
        for channel, subs in self._subscribers.items():
            if subscription_id in subs:
                del subs[subscription_id]
                logger.debug("event_bus: unsubscribe sub_id=%s channel=%s",
                             subscription_id, channel)
                return

    async def close(self) -> None:
        """Clear all subscriptions."""
        self._subscribers.clear()
        logger.debug("event_bus: closed — all subscriptions cleared")
