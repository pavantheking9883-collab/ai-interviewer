"""
WebSocket layer for real-time communication.

Handles interview session connections, message routing, and events.
"""

from app.api.ws.connection_manager import ConnectionManager, ConnectionInfo
from app.api.ws.event_bus import EventBus
from app.api.ws.errors import ErrorCode, ErrorSeverity, WebSocketError
from app.api.ws.messages import (
    ClientMessage,
    ServerMessage,
    ClientMessageType,
    ServerMessageType,
)
from app.api.ws.presence import PresenceTracker
from app.api.ws.router import router as ws_router, set_websocket_dependencies

__all__ = [
    "ConnectionManager",
    "ConnectionInfo",
    "EventBus",
    "ErrorCode",
    "ErrorSeverity",
    "WebSocketError",
    "ClientMessage",
    "ServerMessage",
    "ClientMessageType",
    "ServerMessageType",
    "PresenceTracker",
    "ws_router",
    "set_websocket_dependencies",
]
