"""
Event Integration - Component 12

Publishes LLM events to Phase 6 event bus.
Enables monitoring and coordination with other layers.

Events:
  - LLMStarted
  - LLMCompleted
  - LLMStreaming
  - LLMFailed
  - LLMRetry
  - LLMValidated
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Any

logger = logging.getLogger(__name__)


class LLMEventType:
    """LLM event types."""
    STARTED = "llm.started"
    COMPLETED = "llm.completed"
    STREAMING = "llm.streaming"
    FAILED = "llm.failed"
    RETRY = "llm.retry"
    VALIDATED = "llm.validated"


@dataclass
class LLMEvent:
    """Base LLM event."""
    event_type: str
    context_id: str
    timestamp: datetime
    data: dict = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "event_type": self.event_type,
            "context_id": self.context_id,
            "timestamp": self.timestamp.isoformat(),
            "data": self.data or {},
        }


class LLMEventBus:
    """
    Adapter for Phase 6 event bus integration.
    Publishes LLM events.
    """

    def __init__(self, event_bus: Optional[Any] = None):
        """Initialize event bus adapter."""
        self._event_bus = event_bus

    async def publish_llm_started(self, context_id: str) -> None:
        """Publish LLM started event."""
        event = LLMEvent(
            event_type=LLMEventType.STARTED,
            context_id=context_id,
            timestamp=datetime.now(),
        )

        if self._event_bus:
            try:
                await self._event_bus.publish(event.event_type, event.to_dict())
            except Exception as e:
                logger.error(f"Error publishing event: {e}")

        logger.debug(f"LLMStarted: {context_id}")

    async def publish_llm_completed(self, context_id: str, response: Any) -> None:
        """Publish LLM completed event."""
        event = LLMEvent(
            event_type=LLMEventType.COMPLETED,
            context_id=context_id,
            timestamp=datetime.now(),
            data={
                "latency_ms": response.latency_ms,
                "tokens": response.total_tokens,
                "provider": response.provider,
                "cached": response.cached,
            },
        )

        if self._event_bus:
            try:
                await self._event_bus.publish(event.event_type, event.to_dict())
            except Exception as e:
                logger.error(f"Error publishing event: {e}")

        logger.debug(f"LLMCompleted: {context_id}")

    async def publish_llm_streaming(self, token: str) -> None:
        """Publish streaming token event."""
        event = LLMEvent(
            event_type=LLMEventType.STREAMING,
            context_id="streaming",
            timestamp=datetime.now(),
            data={"token": token},
        )

        if self._event_bus:
            try:
                await self._event_bus.publish(event.event_type, event.to_dict())
            except Exception as e:
                logger.error(f"Error publishing event: {e}")

    async def publish_llm_failed(self, context_id: str, error: Exception) -> None:
        """Publish LLM failed event."""
        event = LLMEvent(
            event_type=LLMEventType.FAILED,
            context_id=context_id,
            timestamp=datetime.now(),
            data={"error": str(error)},
        )

        if self._event_bus:
            try:
                await self._event_bus.publish(event.event_type, event.to_dict())
            except Exception as e:
                logger.error(f"Error publishing event: {e}")

        logger.error(f"LLMFailed: {context_id} - {error}")

    async def publish_llm_validated(self, context_id: str) -> None:
        """Publish response validated event."""
        event = LLMEvent(
            event_type=LLMEventType.VALIDATED,
            context_id=context_id,
            timestamp=datetime.now(),
        )

        if self._event_bus:
            try:
                await self._event_bus.publish(event.event_type, event.to_dict())
            except Exception as e:
                logger.error(f"Error publishing event: {e}")


# Global event bus
_llm_event_bus: Optional[LLMEventBus] = None


def get_llm_event_bus(event_bus: Optional[Any] = None) -> LLMEventBus:
    """Get global LLM event bus."""
    global _llm_event_bus
    if _llm_event_bus is None:
        _llm_event_bus = LLMEventBus(event_bus)
    return _llm_event_bus


def set_llm_event_bus(event_bus: LLMEventBus) -> None:
    """Set global LLM event bus."""
    global _llm_event_bus
    _llm_event_bus = event_bus
