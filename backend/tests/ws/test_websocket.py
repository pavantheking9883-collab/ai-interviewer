"""
WebSocket tests.

Tests for:
- Connection establishment
- Authentication
- Message handling
- Disconnection
- Reconnection
- Heartbeat
"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from app.api.ws.connection_manager import ConnectionManager, ConnectionInfo
from app.api.ws.event_bus import EventBus, UserConnectedEvent
from app.api.ws.messages import ClientMessage, ServerMessage
from app.infrastructure.redis.session_store import SessionStore
from app.infrastructure.redis.token_blacklist import TokenBlacklist


@pytest.fixture
def connection_manager():
    """Create connection manager."""
    return ConnectionManager(heartbeat_interval=5, connection_timeout=10)


@pytest.fixture
def event_bus():
    """Create event bus."""
    return EventBus()


@pytest.fixture
def session_store_mock():
    """Create mock session store."""
    mock = AsyncMock(spec=SessionStore)
    return mock


class TestConnectionManager:
    """Test connection manager."""

    async def test_connect(self, connection_manager):
        """Test connection establishment."""
        websocket_mock = AsyncMock()
        websocket_mock.accept = AsyncMock()

        conn_info = await connection_manager.connect(
            connection_id="conn-1",
            user_id="user-1",
            session_id="session-1",
            interview_id="interview-1",
            websocket=websocket_mock,
        )

        assert conn_info.connection_id == "conn-1"
        assert conn_info.user_id == "user-1"
        assert conn_info.is_active
        assert connection_manager.get_active_count() == 1
        websocket_mock.accept.assert_called_once()

    async def test_disconnect(self, connection_manager):
        """Test disconnection."""
        websocket_mock = AsyncMock()
        websocket_mock.accept = AsyncMock()

        conn_info = await connection_manager.connect(
            connection_id="conn-1",
            user_id="user-1",
            session_id="session-1",
            interview_id="interview-1",
            websocket=websocket_mock,
        )

        removed = await connection_manager.disconnect("conn-1")

        assert removed is not None
        assert not removed.is_active
        assert connection_manager.get_active_count() == 0

    async def test_get_by_session(self, connection_manager):
        """Test getting connections by session."""
        websocket_mock = AsyncMock()
        websocket_mock.accept = AsyncMock()

        await connection_manager.connect(
            connection_id="conn-1",
            user_id="user-1",
            session_id="session-1",
            interview_id="interview-1",
            websocket=websocket_mock,
        )

        await connection_manager.connect(
            connection_id="conn-2",
            user_id="user-2",
            session_id="session-1",
            interview_id="interview-1",
            websocket=websocket_mock,
        )

        conns = connection_manager.get_by_session("session-1")
        assert len(conns) == 2

    async def test_send_json(self, connection_manager):
        """Test sending JSON message."""
        websocket_mock = AsyncMock()
        websocket_mock.accept = AsyncMock()
        websocket_mock.send_json = AsyncMock()

        await connection_manager.connect(
            connection_id="conn-1",
            user_id="user-1",
            session_id="session-1",
            interview_id="interview-1",
            websocket=websocket_mock,
        )

        message = {"type": "PING", "session_id": "session-1"}
        success = await connection_manager.send_json("conn-1", message)

        assert success
        websocket_mock.send_json.assert_called_once()

    async def test_broadcast_to_session(self, connection_manager):
        """Test broadcasting to session."""
        websocket_mock = AsyncMock()
        websocket_mock.accept = AsyncMock()
        websocket_mock.send_json = AsyncMock()

        await connection_manager.connect(
            connection_id="conn-1",
            user_id="user-1",
            session_id="session-1",
            interview_id="interview-1",
            websocket=websocket_mock,
        )

        await connection_manager.connect(
            connection_id="conn-2",
            user_id="user-2",
            session_id="session-1",
            interview_id="interview-1",
            websocket=websocket_mock,
        )

        message = {"type": "STATE_UPDATE", "session_id": "session-1"}
        sent = await connection_manager.broadcast_to_session("session-1", message)

        assert sent == 2


class TestEventBus:
    """Test event bus."""

    async def test_subscribe_and_publish(self, event_bus):
        """Test event subscription and publishing."""
        handler_called = False
        received_event = None

        async def handler(event):
            nonlocal handler_called, received_event
            handler_called = True
            received_event = event

        event_bus.subscribe("user_connected", handler)

        event = UserConnectedEvent(
            user_id="user-1",
            session_id="session-1",
            connection_id="conn-1",
        )

        await event_bus.publish(event)

        assert handler_called
        assert received_event is not None
        assert received_event.event_type == "user_connected"

    async def test_multiple_subscribers(self, event_bus):
        """Test multiple subscribers to same event."""
        handlers_called = []

        async def handler1(event):
            handlers_called.append(1)

        async def handler2(event):
            handlers_called.append(2)

        event_bus.subscribe("session_started", handler1)
        event_bus.subscribe("session_started", handler2)

        from app.api.ws.event_bus import SessionStartedEvent

        event = SessionStartedEvent(
            session_id="session-1",
            user_id="user-1",
            interview_id="interview-1",
        )

        await event_bus.publish(event)

        assert len(handlers_called) == 2
        assert 1 in handlers_called
        assert 2 in handlers_called

    async def test_unsubscribe(self, event_bus):
        """Test unsubscribing from events."""
        handler_called = False

        async def handler(event):
            nonlocal handler_called
            handler_called = True

        unsubscribe = event_bus.subscribe("test_event", handler)
        unsubscribe()

        from app.api.ws.event_bus import Event

        event = Event("test_event", {})
        await event_bus.publish(event)

        assert not handler_called


class TestTokenBlacklist:
    """Test token blacklist."""

    async def test_add_and_check(self, token_blacklist_mock):
        """Test adding and checking blacklisted tokens."""
        # Note: Uses mocked Redis
        token_blacklist_mock = TokenBlacklist(AsyncMock())

        # Mock Redis
        token_blacklist_mock.redis.set = AsyncMock()
        token_blacklist_mock.redis.exists = AsyncMock(return_value=True)

        # Add token
        result = await token_blacklist_mock.add("token-abc123", ttl_seconds=3600)
        assert result

        # Check if blacklisted
        is_blacklisted = await token_blacklist_mock.is_blacklisted("token-abc123")
        assert is_blacklisted


@pytest.fixture
def token_blacklist_mock():
    """Create mock token blacklist."""
    return None
