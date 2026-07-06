"""
Event Dispatcher for Domain Events

Handles publishing domain events to registered handlers.
"""

from abc import ABC, abstractmethod
from collections import defaultdict
from typing import Awaitable, Callable, Type

from app.domain.events.base import DomainEvent


EventHandler = Callable[[DomainEvent], Awaitable[None]]


class IEventDispatcher(ABC):
    """Event dispatcher interface"""

    @abstractmethod
    def register(self, event_type: Type[DomainEvent], handler: EventHandler) -> None:
        """
        Register an event handler for a specific event type
        
        Args:
            event_type: Domain event class
            handler: Async handler function
        """
        pass

    @abstractmethod
    def unregister(self, event_type: Type[DomainEvent], handler: EventHandler) -> None:
        """
        Unregister an event handler
        
        Args:
            event_type: Domain event class
            handler: Handler function to remove
        """
        pass

    @abstractmethod
    async def dispatch(self, event: DomainEvent) -> None:
        """
        Dispatch an event to all registered handlers
        
        Args:
            event: Domain event to dispatch
        """
        pass

    @abstractmethod
    async def dispatch_many(self, events: list[DomainEvent]) -> None:
        """
        Dispatch multiple events
        
        Args:
            events: List of domain events to dispatch
        """
        pass


class InMemoryEventDispatcher(IEventDispatcher):
    """
    In-memory event dispatcher implementation
    
    Dispatches events synchronously to registered handlers within the same process.
    For production, consider using message queue (RabbitMQ, Kafka, etc.)
    """

    def __init__(self):
        self._handlers: dict[Type[DomainEvent], list[EventHandler]] = defaultdict(list)

    def register(self, event_type: Type[DomainEvent], handler: EventHandler) -> None:
        """Register an event handler"""
        if handler not in self._handlers[event_type]:
            self._handlers[event_type].append(handler)

    def unregister(self, event_type: Type[DomainEvent], handler: EventHandler) -> None:
        """Unregister an event handler"""
        if handler in self._handlers[event_type]:
            self._handlers[event_type].remove(handler)

    async def dispatch(self, event: DomainEvent) -> None:
        """
        Dispatch event to all registered handlers
        
        Handlers are called sequentially. If a handler fails, subsequent handlers
        are still called (fire-and-forget pattern).
        """
        event_type = type(event)
        handlers = self._handlers.get(event_type, [])

        # Also check for handlers registered for base classes
        for registered_type in self._handlers.keys():
            if registered_type != event_type and isinstance(event, registered_type):
                handlers.extend(self._handlers[registered_type])

        for handler in handlers:
            try:
                await handler(event)
            except Exception as e:
                # Log error but don't stop other handlers
                # In production, use proper logging
                print(f"Error handling event {event_type.__name__}: {str(e)}")

    async def dispatch_many(self, events: list[DomainEvent]) -> None:
        """Dispatch multiple events"""
        for event in events:
            await self.dispatch(event)

    def clear_handlers(self) -> None:
        """Clear all registered handlers (useful for testing)"""
        self._handlers.clear()

    def get_handler_count(self, event_type: Type[DomainEvent]) -> int:
        """Get number of handlers for an event type (useful for testing)"""
        return len(self._handlers.get(event_type, []))
