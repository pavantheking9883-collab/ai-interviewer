"""
Session store for interview sessions.

Manages distributed session storage with TTL.
"""

import json
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

import structlog

from app.infrastructure.redis.client import RedisClient

logger = structlog.get_logger(__name__)


class SessionStore:
    """
    Distributed session storage for interview sessions.

    Each session stores:
    - session_id (UUID)
    - user_id (UUID)
    - interview_id (UUID)
    - connection_ids (list of WebSocket connection IDs)
    - status (draft, in_progress, paused, completed)
    - stage (waiting_for_user, listening, processing, speaking, question_ready)
    - last_activity (ISO timestamp)
    - created_at (ISO timestamp)
    - updated_at (ISO timestamp)
    """

    def __init__(self, redis: RedisClient, session_ttl_seconds: int = 3600):
        """Initialize session store."""
        self.redis = redis
        self.session_ttl = session_ttl_seconds
        self._prefix = "session:"

    def _key(self, session_id: str) -> str:
        """Get Redis key for session."""
        return f"{self._prefix}{session_id}"

    async def create(
        self,
        session_id: str,
        user_id: str,
        interview_id: str,
        interview_type: str = "technical",
        status: str = "draft",
    ) -> dict:
        """Create a new session."""
        now = datetime.now(timezone.utc).isoformat()

        session_data = {
            "session_id": session_id,
            "user_id": user_id,
            "interview_id": interview_id,
            "interview_type": interview_type,
            "connection_ids": [],
            "status": status,
            "stage": "waiting_for_user",
            "last_activity": now,
            "created_at": now,
            "updated_at": now,
        }

        await self.redis.set_json(
            self._key(session_id),
            session_data,
            ttl=self.session_ttl,
        )

        logger.info(
            "Session created",
            session_id=session_id,
            user_id=user_id,
            interview_id=interview_id,
        )

        return session_data

    async def get(self, session_id: str) -> Optional[dict]:
        """Get session by ID."""
        return await self.redis.get_json(self._key(session_id))

    async def update(self, session_id: str, updates: dict[str, Any]) -> Optional[dict]:
        """Update session fields."""
        session = await self.get(session_id)
        if not session:
            return None

        # Update fields
        for key, value in updates.items():
            if key not in ["session_id", "user_id", "interview_id", "created_at"]:
                session[key] = value

        # Update timestamp
        session["updated_at"] = datetime.now(timezone.utc).isoformat()
        session["last_activity"] = datetime.now(timezone.utc).isoformat()

        await self.redis.set_json(
            self._key(session_id),
            session,
            ttl=self.session_ttl,
        )

        return session

    async def delete(self, session_id: str) -> bool:
        """Delete session."""
        await self.redis.delete(self._key(session_id))
        logger.info("Session deleted", session_id=session_id)
        return True

    async def exists(self, session_id: str) -> bool:
        """Check if session exists."""
        return await self.redis.exists(self._key(session_id))

    # ─────────────────────────────────────────────────────────────────────
    # Connection Management
    # ─────────────────────────────────────────────────────────────────────

    async def add_connection(self, session_id: str, connection_id: str) -> Optional[dict]:
        """Add WebSocket connection to session."""
        session = await self.get(session_id)
        if not session:
            return None

        if connection_id not in session["connection_ids"]:
            session["connection_ids"].append(connection_id)
            await self.update(session_id, {"connection_ids": session["connection_ids"]})
            logger.info(
                "Connection added to session",
                session_id=session_id,
                connection_id=connection_id,
            )

        return session

    async def remove_connection(self, session_id: str, connection_id: str) -> Optional[dict]:
        """Remove WebSocket connection from session."""
        session = await self.get(session_id)
        if not session:
            return None

        if connection_id in session["connection_ids"]:
            session["connection_ids"].remove(connection_id)
            await self.update(session_id, {"connection_ids": session["connection_ids"]})
            logger.info(
                "Connection removed from session",
                session_id=session_id,
                connection_id=connection_id,
            )

        return session

    async def get_connections(self, session_id: str) -> list[str]:
        """Get all connection IDs for session."""
        session = await self.get(session_id)
        if not session:
            return []
        return session.get("connection_ids", [])

    # ─────────────────────────────────────────────────────────────────────
    # Status & Stage Management
    # ─────────────────────────────────────────────────────────────────────

    async def set_status(self, session_id: str, status: str) -> Optional[dict]:
        """Set session status."""
        return await self.update(session_id, {"status": status})

    async def set_stage(self, session_id: str, stage: str) -> Optional[dict]:
        """Set session stage."""
        return await self.update(session_id, {"stage": stage})

    async def get_status(self, session_id: str) -> Optional[str]:
        """Get session status."""
        session = await self.get(session_id)
        if session:
            return session.get("status")
        return None

    async def get_stage(self, session_id: str) -> Optional[str]:
        """Get session stage."""
        session = await self.get(session_id)
        if session:
            return session.get("stage")
        return None

    # ─────────────────────────────────────────────────────────────────────
    # Activity Tracking
    # ─────────────────────────────────────────────────────────────────────

    async def touch(self, session_id: str) -> bool:
        """Update last_activity to now (without modifying other fields)."""
        session = await self.get(session_id)
        if not session:
            return False

        session["last_activity"] = datetime.now(timezone.utc).isoformat()
        await self.redis.set_json(
            self._key(session_id),
            session,
            ttl=self.session_ttl,
        )
        return True

    async def is_stale(self, session_id: str, max_age_seconds: int = 1800) -> bool:
        """Check if session is stale (hasn't been touched recently)."""
        session = await self.get(session_id)
        if not session:
            return True

        last_activity = datetime.fromisoformat(session["last_activity"])
        now = datetime.now(timezone.utc)
        age = (now - last_activity).total_seconds()

        return age > max_age_seconds

    # ─────────────────────────────────────────────────────────────────────
    # Query Operations
    # ─────────────────────────────────────────────────────────────────────

    async def get_by_user(self, user_id: str) -> list[dict]:
        """Get all active sessions for user (scans all sessions)."""
        # Note: In production, maintain a separate index (user_id:sessions set)
        # For now, this is a simple scan. Optimize with indexing if needed.
        sessions = []
        # TODO: Implement scan with pattern matching
        return sessions

    async def get_active_sessions_count(self) -> int:
        """Get count of active sessions."""
        # TODO: Implement with Redis scan or maintain counter
        return 0

    async def get_by_interview(self, interview_id: str) -> Optional[dict]:
        """Get session by interview ID."""
        # TODO: Maintain index of interview_id -> session_id
        return None
