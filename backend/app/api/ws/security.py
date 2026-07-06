"""
WebSocket security layer.

Implements:
- JWT validation
- Origin validation
- Rate limiting hooks
- Connection limits
- Session ownership verification
"""

from typing import Optional

import structlog
from fastapi import WebSocket

logger = structlog.get_logger(__name__)


class WebSocketSecurity:
    """WebSocket security enforcement."""

    def __init__(
        self,
        allow_origins: list[str] = None,
        max_connections_per_user: int = 5,
        max_connections_per_ip: int = 10,
    ):
        """
        Initialize WebSocket security.

        Args:
            allow_origins: Allowed origins for CORS
            max_connections_per_user: Max concurrent connections per user
            max_connections_per_ip: Max concurrent connections per IP
        """
        self.allow_origins = allow_origins or ["*"]
        self.max_connections_per_user = max_connections_per_user
        self.max_connections_per_ip = max_connections_per_ip
        self.user_connections: dict[str, int] = {}
        self.ip_connections: dict[str, int] = {}

    async def validate_origin(self, websocket: WebSocket) -> bool:
        """
        Validate request origin.

        Args:
            websocket: WebSocket connection

        Returns:
            True if origin is allowed
        """
        if "*" in self.allow_origins:
            return True

        origin = websocket.headers.get("origin", "")
        is_allowed = origin in self.allow_origins

        if not is_allowed:
            logger.warning(
                "WebSocket rejected: invalid origin",
                origin=origin,
            )

        return is_allowed

    async def validate_jwt(self, token: str) -> Optional[dict]:
        """
        Validate JWT token.

        Args:
            token: JWT token string

        Returns:
            Token payload if valid, None otherwise
        """
        # TODO: Implement real JWT validation using PyJWT
        # For now: mock validation
        if not token:
            logger.warning("WebSocket rejected: empty token")
            return None

        # Mock: extract user_id from token
        # In production: verify signature and expiration
        try:
            # Placeholder: In production, decode with public key
            user_id = "mock-user-id"
            return {"user_id": user_id}
        except Exception as e:
            logger.warning("WebSocket JWT validation failed", error=str(e))
            return None

    async def check_connection_limit_user(self, user_id: str) -> bool:
        """
        Check if user has reached connection limit.

        Args:
            user_id: User ID

        Returns:
            True if connection is allowed
        """
        current = self.user_connections.get(user_id, 0)

        if current >= self.max_connections_per_user:
            logger.warning(
                "WebSocket rejected: user connection limit reached",
                user_id=user_id,
                current=current,
                max=self.max_connections_per_user,
            )
            return False

        return True

    async def check_connection_limit_ip(self, ip: str) -> bool:
        """
        Check if IP has reached connection limit.

        Args:
            ip: Client IP address

        Returns:
            True if connection is allowed
        """
        current = self.ip_connections.get(ip, 0)

        if current >= self.max_connections_per_ip:
            logger.warning(
                "WebSocket rejected: IP connection limit reached",
                ip=ip,
                current=current,
                max=self.max_connections_per_ip,
            )
            return False

        return True

    def register_connection(self, user_id: str, ip: str) -> None:
        """Register connection for user and IP."""
        self.user_connections[user_id] = self.user_connections.get(user_id, 0) + 1
        self.ip_connections[ip] = self.ip_connections.get(ip, 0) + 1

    def unregister_connection(self, user_id: str, ip: str) -> None:
        """Unregister connection for user and IP."""
        self.user_connections[user_id] = max(0, self.user_connections.get(user_id, 1) - 1)
        self.ip_connections[ip] = max(0, self.ip_connections.get(ip, 1) - 1)

    async def verify_session_ownership(
        self,
        user_id: str,
        session_user_id: str,
    ) -> bool:
        """
        Verify user owns the session.

        Args:
            user_id: User attempting access
            session_user_id: Session owner user ID

        Returns:
            True if user owns session
        """
        if user_id != session_user_id:
            logger.warning(
                "WebSocket rejected: session ownership mismatch",
                user_id=user_id,
                session_user_id=session_user_id,
            )
            return False

        return True

    def get_stats(self) -> dict:
        """Get security statistics."""
        return {
            "allow_origins": self.allow_origins,
            "max_connections_per_user": self.max_connections_per_user,
            "max_connections_per_ip": self.max_connections_per_ip,
            "active_users": len(self.user_connections),
            "active_ips": len(self.ip_connections),
            "user_connection_distribution": {
                k: v for k, v in self.user_connections.items() if v > 0
            },
            "ip_connection_distribution": {
                k: v for k, v in self.ip_connections.items() if v > 0
            },
        }


class RateLimiter:
    """Rate limiting for WebSocket operations."""

    def __init__(
        self,
        messages_per_second: int = 10,
        connections_per_minute: int = 60,
    ):
        """
        Initialize rate limiter.

        Args:
            messages_per_second: Max messages per second
            connections_per_minute: Max connections per minute
        """
        self.messages_per_second = messages_per_second
        self.connections_per_minute = connections_per_minute
        self.message_counts: dict[str, list[float]] = {}  # connection_id -> timestamps
        self.connection_counts: dict[str, list[float]] = {}  # ip -> timestamps

    async def check_message_rate(self, connection_id: str) -> bool:
        """
        Check if connection has exceeded message rate limit.

        Args:
            connection_id: Connection ID

        Returns:
            True if message is allowed
        """
        import time

        now = time.time()
        cutoff = now - 1.0  # 1 second window

        # Get timestamps within window
        timestamps = self.message_counts.get(connection_id, [])
        valid_timestamps = [t for t in timestamps if t > cutoff]

        if len(valid_timestamps) >= self.messages_per_second:
            logger.warning(
                "Message rate limit exceeded",
                connection_id=connection_id,
                messages_per_second=self.messages_per_second,
            )
            return False

        # Record this message
        valid_timestamps.append(now)
        self.message_counts[connection_id] = valid_timestamps[-self.messages_per_second :]

        return True

    async def check_connection_rate(self, ip: str) -> bool:
        """
        Check if IP has exceeded connection rate limit.

        Args:
            ip: Client IP address

        Returns:
            True if connection is allowed
        """
        import time

        now = time.time()
        cutoff = now - 60.0  # 1 minute window

        # Get timestamps within window
        timestamps = self.connection_counts.get(ip, [])
        valid_timestamps = [t for t in timestamps if t > cutoff]

        if len(valid_timestamps) >= self.connections_per_minute:
            logger.warning(
                "Connection rate limit exceeded",
                ip=ip,
                connections_per_minute=self.connections_per_minute,
            )
            return False

        # Record this connection
        valid_timestamps.append(now)
        self.connection_counts[ip] = valid_timestamps

        return True
