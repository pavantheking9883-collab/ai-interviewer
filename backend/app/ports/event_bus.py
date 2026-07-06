"""
Event Bus port.

All modules communicate through domain events via this interface.
Decouples producers from consumers — no direct method calls between engines.

Implementations:
  - RedisEventBusAdapter  (production — Redis Pub/Sub)
  - InMemoryEventBusAdapter  (development / testing)
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable, Awaitable

from app.shared.events import DomainEvent


# Type alias for async event handler
EventHandler = Callable[[DomainEvent], Awaitable[None]]


class EventBus(ABC):
    """Abstract interface for the domain event bus."""

    @abstractmethod
    async def publish(self, channel: str, event: DomainEvent) -> None:
        """
        Publish a domain event to a named channel.

        Args:
            channel: Routing key, e.g. 'session:{session_id}' or 'global'.
            event:   Immutable domain event dataclass.

        All subscribers on the channel receive the event asynchronously.
        Publishing is fire-and-forget from the caller's perspective.
        """
        raise NotImplementedError

    @abstractmethod
    async def subscribe(self, channel: str, handler: EventHandler) -> str:
        """
        Register an async handler for events on a channel.

        Args:
            channel: Channel pattern to subscribe to.
                     Supports wildcards: 'session:*' matches all sessions.
            handler: Async callable receiving a DomainEvent.

        Returns:
            subscription_id: Use this to unsubscribe later.
        """
        raise NotImplementedError

    @abstractmethod
    async def unsubscribe(self, subscription_id: str) -> None:
        """
        Remove a subscription.

        Args:
            subscription_id: ID returned by subscribe().
        """
        raise NotImplementedError

    @abstractmethod
    async def close(self) -> None:
        """Gracefully shut down all subscriptions and connections."""
        raise NotImplementedError
