"""
Presence tracking for connected users and active interviews.

Tracks:
- Connected users
- Active interviews
- Disconnected clients
- Reconnect timeout
"""

import time
from typing import Optional

import structlog

from app.infrastructure.redis.client import RedisClient

logger = structlog.get_logger(__name__)


class PresenceTracker:
    """
    Track user presence and interview activity.

    Uses Redis sets and hashes to maintain:
    - Active sessions
    - User connections
    - Interview status
    - Reconnect tokens
    """

    def __init__(self, redis: RedisClient):
        """Initialize presence tracker."""
        self.redis = redis
        self._prefix = "presence:"
        self.reconnect_timeout = 300  # 5 minutes

    def _session_key(self, session_id: str) -> str:
        """Get Redis key for session."""
        return f"{self._prefix}session:{session_id}"

    def _user_sessions_key(self, user_id: str) -> str:
        """Get Redis key for user's sessions."""
        return f"{self._prefix}user:{user_id}:sessions"

    def _interview_key(self, interview_id: str) -> str:
        """Get Redis key for interview."""
        return f"{self._prefix}interview:{interview_id}"

    # ─────────────────────────────────────────────────────────────────────
    # Session Presence
    # ─────────────────────────────────────────────────────────────────────

    async def session_started(self, session_id: str, user_id: str, interview_id: str) -> None:
        """Mark session as started."""
        now = time.time()

        # Store session presence
        await self.redis.hset(
            self._session_key(session_id),
            "user_id",
            user_id,
        )
        await self.redis.hset(
            self._session_key(session_id),
            "interview_id",
            interview_id,
        )
        await self.redis.hset(
            self._session_key(session_id),
            "started_at",
            str(now),
        )
        await self.redis.hset(
            self._session_key(session_id),
            "last_activity",
            str(now),
        )

        # Add to user's sessions
        await self.redis.sadd(self._user_sessions_key(user_id), session_id)

        # Add to active interviews
        await self.redis.sadd(self._interview_key(interview_id), session_id)

        logger.info(
            "Session presence started",
            session_id=session_id,
            user_id=user_id,
            interview_id=interview_id,
        )

    async def session_ended(self, session_id: str, user_id: str, interview_id: str) -> None:
        """Mark session as ended."""
        # Remove from user's sessions
        await self.redis.srem(self._user_sessions_key(user_id), session_id)

        # Remove from active interviews
        await self.redis.srem(self._interview_key(interview_id), session_id)

        # Delete session presence
        await self.redis.delete(self._session_key(session_id))

        logger.info(
            "Session presence ended",
            session_id=session_id,
            user_id=user_id,
            interview_id=interview_id,
        )

    async def touch_session(self, session_id: str) -> None:
        """Update last activity for session."""
        await self.redis.hset(
            self._session_key(session_id),
            "last_activity",
            str(time.time()),
        )

    async def get_session_info(self, session_id: str) -> Optional[dict]:
        """Get session presence info."""
        info = await self.redis.hgetall(self._session_key(session_id))
        if not info:
            return None
        return info

    # ─────────────────────────────────────────────────────────────────────
    # User Presence
    # ─────────────────────────────────────────────────────────────────────

    async def get_user_active_sessions(self, user_id: str) -> list[str]:
        """Get all active sessions for user."""
        sessions = await self.redis.smembers(self._user_sessions_key(user_id))
        return list(sessions) if sessions else []

    async def is_user_active(self, user_id: str) -> bool:
        """Check if user has active sessions."""
        sessions = await self.get_user_active_sessions(user_id)
        return len(sessions) > 0

    # ─────────────────────────────────────────────────────────────────────
    # Interview Presence
    # ─────────────────────────────────────────────────────────────────────

    async def get_interview_sessions(self, interview_id: str) -> list[str]:
        """Get all sessions for interview."""
        sessions = await self.redis.smembers(self._interview_key(interview_id))
        return list(sessions) if sessions else []

    async def is_interview_active(self, interview_id: str) -> bool:
        """Check if interview has active sessions."""
        sessions = await self.get_interview_sessions(interview_id)
        return len(sessions) > 0

    # ─────────────────────────────────────────────────────────────────────
    # Reconnect Tokens
    # ─────────────────────────────────────────────────────────────────────

    async def create_reconnect_token(
        self,
        session_id: str,
        connection_id: str,
    ) -> str:
        """
        Create reconnect token for temporary disconnection.

        Allows client to reconnect within timeout without losing state.
        """
        import secrets

        token = secrets.token_urlsafe(32)
        key = f"{self._prefix}reconnect:{token}"

        data = {
            "session_id": session_id,
            "connection_id": connection_id,
            "created_at": str(time.time()),
        }

        await self.redis.set_json(key, data, ttl=self.reconnect_timeout)

        logger.info(
            "Reconnect token created",
            session_id=session_id,
            connection_id=connection_id,
            token_ttl=self.reconnect_timeout,
        )

        return token

    async def validate_reconnect_token(self, token: str) -> Optional[dict]:
        """
        Validate and retrieve reconnect token data.

        Returns None if token expired or invalid.
        """
        key = f"{self._prefix}reconnect:{token}"
        data = await self.redis.get_json(key)

        if data:
            logger.info(
                "Reconnect token validated",
                session_id=data.get("session_id"),
            )

        return data

    async def consume_reconnect_token(self, token: str) -> Optional[dict]:
        """
        Validate and delete reconnect token (one-time use).

        Returns None if token expired or invalid.
        """
        data = await self.validate_reconnect_token(token)

        if data:
            key = f"{self._prefix}reconnect:{token}"
            await self.redis.delete(key)
            logger.info(
                "Reconnect token consumed",
                session_id=data.get("session_id"),
            )

        return data

    # ─────────────────────────────────────────────────────────────────────
    # Statistics
    # ─────────────────────────────────────────────────────────────────────

    async def get_stats(self) -> dict:
        """Get presence statistics."""
        # Note: This requires SCAN for accurate count in production
        # For now, returns estimate
        return {
            "method": "estimate",
            "note": "Use Redis SCAN for accurate counts in production",
        }
