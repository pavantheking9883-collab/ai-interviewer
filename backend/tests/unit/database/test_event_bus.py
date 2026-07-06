"""
Unit tests for InMemoryEventBusAdapter.

No external dependencies — pure asyncio in-process tests.

Markers: unit
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone

import pytest

from app.adapters.events.inmemory_event_bus import InMemoryEventBusAdapter
from app.shared.events import DomainEvent


# ── Minimal test event ─────────────────────────────────────────────────────

@dataclass(frozen=True)
class _TestEvent(DomainEvent):
    payload: str = "test"


def _make_event() -> _TestEvent:
    return _TestEvent(
        event_id="evt-001",
        session_id="sess-001",
        occurred_at=datetime.now(tz=timezone.utc),
        payload="hello",
    )


# ── Tests ──────────────────────────────────────────────────────────────────

class TestInMemoryEventBus:

    @pytest.fixture
    def bus(self) -> InMemoryEventBusAdapter:
        return InMemoryEventBusAdapter()

    async def test_publish_to_subscribed_channel_calls_handler(self, bus):
        received: list[DomainEvent] = []

        async def handler(event: DomainEvent) -> None:
            received.append(event)

        await bus.subscribe("session:abc", handler)
        await bus.publish("session:abc", _make_event())

        # Allow the asyncio task to complete
        await asyncio.sleep(0)

        assert len(received) == 1
        assert received[0].payload == "hello"

    async def test_publish_with_no_subscribers_does_not_raise(self, bus):
        """Publishing to a channel with no subscribers must be a no-op."""
        await bus.publish("session:empty", _make_event())  # must not raise

    async def test_multiple_subscribers_all_receive_event(self, bus):
        counts = [0, 0]

        async def handler_a(e: DomainEvent) -> None:
            counts[0] += 1

        async def handler_b(e: DomainEvent) -> None:
            counts[1] += 1

        await bus.subscribe("ch", handler_a)
        await bus.subscribe("ch", handler_b)
        await bus.publish("ch", _make_event())
        await asyncio.sleep(0)

        assert counts == [1, 1]

    async def test_unsubscribe_removes_handler(self, bus):
        received: list[DomainEvent] = []

        async def handler(e: DomainEvent) -> None:
            received.append(e)

        sub_id = await bus.subscribe("ch", handler)
        await bus.unsubscribe(sub_id)
        await bus.publish("ch", _make_event())
        await asyncio.sleep(0)

        assert len(received) == 0

    async def test_unsubscribe_unknown_id_does_not_raise(self, bus):
        """Unsubscribing a non-existent ID must be a silent no-op."""
        await bus.unsubscribe("non-existent-id")  # must not raise

    async def test_failing_handler_does_not_crash_other_handlers(self, bus):
        received: list[DomainEvent] = []

        async def bad_handler(e: DomainEvent) -> None:
            raise RuntimeError("handler blew up")

        async def good_handler(e: DomainEvent) -> None:
            received.append(e)

        await bus.subscribe("ch", bad_handler)
        await bus.subscribe("ch", good_handler)
        await bus.publish("ch", _make_event())
        await asyncio.sleep(0)

        # good_handler still received the event
        assert len(received) == 1

    async def test_close_clears_all_subscriptions(self, bus):
        received: list[DomainEvent] = []

        async def handler(e: DomainEvent) -> None:
            received.append(e)

        await bus.subscribe("ch", handler)
        await bus.close()
        await bus.publish("ch", _make_event())
        await asyncio.sleep(0)

        assert len(received) == 0

    async def test_multiple_channels_are_isolated(self, bus):
        ch1_received: list[DomainEvent] = []
        ch2_received: list[DomainEvent] = []

        async def h1(e: DomainEvent) -> None:
            ch1_received.append(e)

        async def h2(e: DomainEvent) -> None:
            ch2_received.append(e)

        await bus.subscribe("channel:1", h1)
        await bus.subscribe("channel:2", h2)

        await bus.publish("channel:1", _make_event())
        await asyncio.sleep(0)

        assert len(ch1_received) == 1
        assert len(ch2_received) == 0
