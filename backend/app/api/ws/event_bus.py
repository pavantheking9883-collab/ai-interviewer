"""
Internal event bus for real-time communication.

Publish/subscribe pattern for infrastructure events.
No business logic - just infrastructure events.
"""

import asyncio
from typing import Callable, Optional

import structlog

logger = structlog.get_logger(__name__)


class Event:
    """Base class for all events."""

    def __init__(self, event_type: str, data: dict = None):
        self.event_type = event_type
        self.data = data or {}


class UserConnectedEvent(Event):
    """User connected to interview session."""

    def __init__(self, user_id: str, session_id: str, connection_id: str):
        super().__init__(
            "user_connected",
            {
                "user_id": user_id,
                "session_id": session_id,
                "connection_id": connection_id,
            },
        )


class UserDisconnectedEvent(Event):
    """User disconnected from interview session."""

    def __init__(self, user_id: str, session_id: str, connection_id: str):
        super().__init__(
            "user_disconnected",
            {
                "user_id": user_id,
                "session_id": session_id,
                "connection_id": connection_id,
            },
        )


class SessionStartedEvent(Event):
    """Interview session started."""

    def __init__(self, session_id: str, user_id: str, interview_id: str):
        super().__init__(
            "session_started",
            {
                "session_id": session_id,
                "user_id": user_id,
                "interview_id": interview_id,
            },
        )


class SessionEndedEvent(Event):
    """Interview session ended."""

    def __init__(self, session_id: str, user_id: str, reason: str = ""):
        super().__init__(
            "session_ended",
            {
                "session_id": session_id,
                "user_id": user_id,
                "reason": reason,
            },
        )


class SessionPausedEvent(Event):
    """Interview session paused."""

    def __init__(self, session_id: str):
        super().__init__("session_paused", {"session_id": session_id})


class SessionResumedEvent(Event):
    """Interview session resumed."""

    def __init__(self, session_id: str):
        super().__init__("session_resumed", {"session_id": session_id})


class MessageReceivedEvent(Event):
    """Message received from user."""

    def __init__(self, session_id: str, connection_id: str, message: dict):
        super().__init__(
            "message_received",
            {
                "session_id": session_id,
                "connection_id": connection_id,
                "message": message,
            },
        )


class ErrorEvent(Event):
    """Error occurred."""

    def __init__(self, session_id: str, error_code: str, message: str):
        super().__init__(
            "error",
            {
                "session_id": session_id,
                "error_code": error_code,
                "message": message,
            },
        )


# =============================================================================
# Event Bus
# =============================================================================


class EventBus:
    """
    In-memory event bus for infrastructure events.

    Supports publish/subscribe with async handlers.
    """

    def __init__(self):
        """Initialize event bus."""
        self.subscribers: dict[str, list[Callable]] = {}
        self._lock = asyncio.Lock()

    def subscribe(self, event_type: str, handler: Callable) -> Callable:
        """
        Subscribe to events.

        Args:
            event_type: Event type name
            handler: Async handler function

        Returns:
            Unsubscribe function
        """
        if event_type not in self.subscribers:
            self.subscribers[event_type] = []

        self.subscribers[event_type].append(handler)

        logger.info("Event handler subscribed", event_type=event_type)

        # Return unsubscribe function
        def unsubscribe():
            self.subscribers[event_type].remove(handler)
            logger.info("Event handler unsubscribed", event_type=event_type)

        return unsubscribe

    async def publish(self, event: Event) -> None:
        """
        Publish event to all subscribers.

        Args:
            event: Event to publish
        """
        handlers = self.subscribers.get(event.event_type, [])

        if not handlers:
            logger.debug("No handlers for event", event_type=event.event_type)
            return

        logger.info(
            "Publishing event",
            event_type=event.event_type,
            handlers=len(handlers),
        )

        # Call all handlers concurrently
        tasks = [handler(event) for handler in handlers]
        await asyncio.gather(*tasks, return_exceptions=True)

    async def publish_and_wait(self, event: Event) -> None:
        """
        Publish event and wait for all handlers to complete.

        Args:
            event: Event to publish
        """
        await self.publish(event)

    def get_subscribers_count(self, event_type: Optional[str] = None) -> int:
        """Get count of subscribers for event type."""
        if event_type:
            return len(self.subscribers.get(event_type, []))
        return sum(len(handlers) for handlers in self.subscribers.values())

    def get_stats(self) -> dict:
        """Get event bus statistics."""
        return {
            "event_types": len(self.subscribers),
            "total_subscribers": self.get_subscribers_count(),
            "subscriptions": {
                event_type: len(handlers)
                for event_type, handlers in self.subscribers.items()
            },
        }


# Global event bus instance
_event_bus: Optional[EventBus] = None


def get_event_bus() -> EventBus:
    """Get or create global event bus."""
    global _event_bus
    if _event_bus is None:
        _event_bus = EventBus()
    return _event_bus
