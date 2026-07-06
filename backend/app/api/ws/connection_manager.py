"""
WebSocket connection manager.

Handles connection lifecycle: connect, disconnect, reconnect, heartbeat.
"""

import asyncio
import time
from typing import Optional

import structlog
from fastapi import WebSocket, WebSocketDisconnect

from app.api.ws.messages import ClientMessage, ServerMessage

logger = structlog.get_logger(__name__)


class ConnectionInfo:
    """Metadata about a WebSocket connection."""

    def __init__(
        self,
        connection_id: str,
        user_id: str,
        session_id: str,
        interview_id: str,
        websocket: WebSocket,
    ):
        self.connection_id = connection_id
        self.user_id = user_id
        self.session_id = session_id
        self.interview_id = interview_id
        self.websocket = websocket
        self.connected_at = time.time()
        self.last_activity = time.time()
        self.is_active = True
        self.reconnect_token: Optional[str] = None

    def touch(self) -> None:
        """Update last activity time."""
        self.last_activity = time.time()

    def get_age(self) -> float:
        """Get connection age in seconds."""
        return time.time() - self.connected_at

    def get_idle_time(self) -> float:
        """Get idle time in seconds."""
        return time.time() - self.last_activity


class ConnectionManager:
    """
    Manages WebSocket connections.

    Responsibilities:
    - Track active connections
    - Handle connect/disconnect
    - Send/receive messages
    - Heartbeat management
    - Connection timeout detection
    - Reconnection logic
    """

    def __init__(
        self,
        heartbeat_interval: int = 30,
        connection_timeout: int = 60,
    ):
        """
        Initialize connection manager.

        Args:
            heartbeat_interval: Seconds between heartbeats
            connection_timeout: Seconds before connection is considered dead
        """
        self.connections: dict[str, ConnectionInfo] = {}
        self.heartbeat_interval = heartbeat_interval
        self.connection_timeout = connection_timeout

    async def connect(
        self,
        connection_id: str,
        user_id: str,
        session_id: str,
        interview_id: str,
        websocket: WebSocket,
    ) -> ConnectionInfo:
        """
        Register new WebSocket connection.

        Args:
            connection_id: Unique connection ID
            user_id: User ID
            session_id: Interview session ID
            interview_id: Interview ID
            websocket: FastAPI WebSocket connection

        Returns:
            ConnectionInfo object
        """
        await websocket.accept()

        conn_info = ConnectionInfo(
            connection_id=connection_id,
            user_id=user_id,
            session_id=session_id,
            interview_id=interview_id,
            websocket=websocket,
        )

        self.connections[connection_id] = conn_info

        logger.info(
            "WebSocket connected",
            connection_id=connection_id,
            user_id=user_id,
            session_id=session_id,
            total_connections=len(self.connections),
        )

        return conn_info

    async def disconnect(self, connection_id: str) -> Optional[ConnectionInfo]:
        """
        Unregister WebSocket connection.

        Args:
            connection_id: Connection ID to disconnect

        Returns:
            Removed ConnectionInfo or None if not found
        """
        conn_info = self.connections.pop(connection_id, None)

        if conn_info:
            conn_info.is_active = False
            logger.info(
                "WebSocket disconnected",
                connection_id=connection_id,
                user_id=conn_info.user_id,
                session_id=conn_info.session_id,
                duration_seconds=conn_info.get_age(),
                total_connections=len(self.connections),
            )

        return conn_info

    def get_connection(self, connection_id: str) -> Optional[ConnectionInfo]:
        """Get connection by ID."""
        return self.connections.get(connection_id)

    def get_by_session(self, session_id: str) -> list[ConnectionInfo]:
        """Get all connections for a session."""
        return [
            conn
            for conn in self.connections.values()
            if conn.session_id == session_id and conn.is_active
        ]

    def get_by_user(self, user_id: str) -> list[ConnectionInfo]:
        """Get all connections for a user."""
        return [
            conn
            for conn in self.connections.values()
            if conn.user_id == user_id and conn.is_active
        ]

    def get_active_count(self) -> int:
        """Get total active connections."""
        return sum(1 for conn in self.connections.values() if conn.is_active)

    # ─────────────────────────────────────────────────────────────────────
    # Message Handling
    # ─────────────────────────────────────────────────────────────────────

    async def send_json(
        self,
        connection_id: str,
        message: dict | ServerMessage,
    ) -> bool:
        """Send JSON message to connection."""
        conn_info = self.get_connection(connection_id)
        if not conn_info or not conn_info.is_active:
            return False

        try:
            if isinstance(message, ServerMessage):
                await conn_info.websocket.send_json(message.model_dump())
            else:
                await conn_info.websocket.send_json(message)

            conn_info.touch()
            return True

        except Exception as e:
            logger.error(
                "Failed to send message",
                connection_id=connection_id,
                error=str(e),
            )
            await self.disconnect(connection_id)
            return False

    async def broadcast_to_session(
        self,
        session_id: str,
        message: dict | ServerMessage,
        exclude_connection_id: Optional[str] = None,
    ) -> int:
        """
        Send message to all connections in a session.

        Args:
            session_id: Session ID
            message: Message to send
            exclude_connection_id: Connection ID to exclude (optional)

        Returns:
            Number of messages sent
        """
        connections = self.get_by_session(session_id)
        sent_count = 0

        for conn in connections:
            if exclude_connection_id and conn.connection_id == exclude_connection_id:
                continue

            if await self.send_json(conn.connection_id, message):
                sent_count += 1

        return sent_count

    async def receive_json(self, connection_id: str) -> Optional[dict]:
        """Receive JSON message from connection."""
        conn_info = self.get_connection(connection_id)
        if not conn_info or not conn_info.is_active:
            return None

        try:
            data = await conn_info.websocket.receive_json()
            conn_info.touch()
            return data

        except WebSocketDisconnect:
            await self.disconnect(connection_id)
            return None

        except Exception as e:
            logger.error(
                "Failed to receive message",
                connection_id=connection_id,
                error=str(e),
            )
            await self.disconnect(connection_id)
            return None

    # ─────────────────────────────────────────────────────────────────────
    # Heartbeat & Health
    # ─────────────────────────────────────────────────────────────────────

    async def heartbeat_loop(self) -> None:
        """
        Periodic heartbeat task.

        Sends heartbeat pings and detects stale connections.
        """
        while True:
            try:
                await asyncio.sleep(self.heartbeat_interval)

                # Send heartbeat to all active connections
                for conn_id, conn_info in list(self.connections.items()):
                    if not conn_info.is_active:
                        continue

                    # Check for timeout
                    if conn_info.get_idle_time() > self.connection_timeout:
                        logger.warning(
                            "Connection timeout detected",
                            connection_id=conn_id,
                            idle_seconds=conn_info.get_idle_time(),
                        )
                        await self.disconnect(conn_id)
                        continue

                    # Send heartbeat
                    try:
                        await conn_info.websocket.send_json(
                            {
                                "type": "PONG",
                                "session_id": conn_info.session_id,
                                "timestamp": time.time(),
                            }
                        )
                        conn_info.touch()
                    except Exception as e:
                        logger.warning(
                            "Heartbeat failed",
                            connection_id=conn_id,
                            error=str(e),
                        )
                        await self.disconnect(conn_id)

            except Exception as e:
                logger.error("Heartbeat loop error", error=str(e))
                await asyncio.sleep(self.heartbeat_interval)

    def get_stats(self) -> dict:
        """Get connection manager statistics."""
        active_connections = [c for c in self.connections.values() if c.is_active]

        return {
            "total_connections": len(self.connections),
            "active_connections": len(active_connections),
            "heartbeat_interval": self.heartbeat_interval,
            "connection_timeout": self.connection_timeout,
        }
