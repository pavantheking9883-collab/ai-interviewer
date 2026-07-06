"""
Interview Session Manager - Component 1

Manages the complete interview lifecycle:
  start → pause → resume → complete / cancel / fail / timeout / reconnect

Each session owns its own StateMachine instance. The manager holds
all active sessions in-memory (a real deployment would back this with
Redis/DB via Phase 2 infrastructure - not done here per constraints).
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime
from typing import Dict, List, Optional

from .config import get_interview_config
from .exceptions import (
    InterviewTimeout,
    SessionAlreadyActive,
    SessionNotFound,
)
from .models import (
    CandidateProfile,
    Difficulty,
    InterviewSession,
    InterviewState,
    InterviewStats,
    InterviewType,
    Topic,
)
from .state_machine import InterviewStateMachine

logger = logging.getLogger(__name__)


class InterviewSessionManager:
    """
    Manages creation, lookup, and lifecycle of all interview sessions.

    Thread-safe via per-session locks.
    """

    def __init__(self) -> None:
        self._config = get_interview_config()
        # session_id → InterviewSession
        self._sessions: Dict[str, InterviewSession] = {}
        # session_id → StateMachine
        self._machines: Dict[str, InterviewStateMachine] = {}
        # session_id → asyncio.Task (timeout watchdog)
        self._timeout_tasks: Dict[str, asyncio.Task] = {}
        # session_id → elapsed timer start
        self._timers: Dict[str, float] = {}
        self._lock = asyncio.Lock()

    # ------------------------------------------------------------------ #
    #  Lifecycle                                                           #
    # ------------------------------------------------------------------ #

    async def create_session(
        self,
        session_id: str,
        candidate: CandidateProfile,
        interview_type: InterviewType = InterviewType.TECHNICAL,
        topics: Optional[List[Topic]] = None,
        difficulty: Optional[Difficulty] = None,
        duration_minutes: Optional[int] = None,
    ) -> InterviewSession:
        """
        Create and register a new interview session.

        Does NOT start the interview; caller must call start_interview().
        """
        async with self._lock:
            if session_id in self._sessions:
                raise SessionAlreadyActive(session_id)

            session = InterviewSession(
                session_id=session_id,
                candidate=candidate,
                interview_type=interview_type,
                state=InterviewState.CREATED,
                difficulty=difficulty or Difficulty(self._config.initial_difficulty),
                topics=topics or self._build_default_topics(interview_type),
                duration_minutes=duration_minutes or self._config.duration_minutes,
                stats=InterviewStats(),
            )
            machine = InterviewStateMachine(
                session_id=session_id,
                initial_state=InterviewState.CREATED,
            )
            self._sessions[session_id] = session
            self._machines[session_id] = machine

            logger.info("Session created: %s (type=%s)", session_id, interview_type.value)
            return session

    async def start_interview(self, session_id: str) -> InterviewSession:
        """
        Transition CREATED → INITIALIZING → WAITING_FOR_CANDIDATE.
        Starts the elapsed-time timer and the timeout watchdog.
        """
        session = await self._get_session(session_id)
        machine = self._machines[session_id]

        await machine.transition(
            InterviewState.INITIALIZING,
            trigger="start_interview",
            reason="Interview started",
        )
        session.state = InterviewState.INITIALIZING

        # Simulate context loading then move to WAITING_FOR_CANDIDATE
        await machine.transition(
            InterviewState.WAITING_FOR_CANDIDATE,
            trigger="context_loaded",
            reason="Context initialised",
        )
        session.state = InterviewState.WAITING_FOR_CANDIDATE
        session.started_at = datetime.now()
        self._timers[session_id] = time.monotonic()

        # Launch timeout watchdog
        self._timeout_tasks[session_id] = asyncio.create_task(
            self._timeout_watchdog(session_id)
        )

        logger.info("Interview started: %s", session_id)
        return session

    async def pause_interview(self, session_id: str) -> InterviewSession:
        """Pause an active interview (persists elapsed time)."""
        session = await self._get_session(session_id)
        if not session.is_active:
            raise SessionNotFound(session_id)

        # Accumulate elapsed time
        session.elapsed_seconds += self._lap_timer(session_id)
        session.paused_at = datetime.now()
        session.state = session.state  # stays in current state logically

        # Cancel watchdog while paused
        await self._cancel_watchdog(session_id)

        logger.info("Interview paused: %s (elapsed=%.1fs)", session_id, session.elapsed_seconds)
        return session

    async def resume_interview(self, session_id: str) -> InterviewSession:
        """Resume a paused interview."""
        session = await self._get_session(session_id)
        session.paused_at = None
        self._timers[session_id] = time.monotonic()

        # Re-launch watchdog
        self._timeout_tasks[session_id] = asyncio.create_task(
            self._timeout_watchdog(session_id)
        )

        logger.info("Interview resumed: %s", session_id)
        return session

    async def complete_interview(self, session_id: str) -> InterviewSession:
        """Mark interview as COMPLETED."""
        session, machine = await self._get_session_and_machine(session_id)

        session.elapsed_seconds += self._lap_timer(session_id)
        await machine.transition(
            InterviewState.COMPLETED,
            trigger="complete_interview",
            reason="All topics covered / time up",
        )
        session.state = InterviewState.COMPLETED
        session.completed_at = datetime.now()
        session.state_history = machine.get_history_dicts()

        await self._cancel_watchdog(session_id)
        logger.info("Interview completed: %s", session_id)
        return session

    async def cancel_interview(self, session_id: str, reason: str = "") -> InterviewSession:
        """Cancel an interview from any active state."""
        session, machine = await self._get_session_and_machine(session_id)

        session.elapsed_seconds += self._lap_timer(session_id)
        await machine.transition(
            InterviewState.CANCELLED,
            trigger="cancel_interview",
            reason=reason or "Cancelled by user",
        )
        session.state = InterviewState.CANCELLED
        session.completed_at = datetime.now()
        session.state_history = machine.get_history_dicts()

        await self._cancel_watchdog(session_id)
        logger.info("Interview cancelled: %s (%s)", session_id, reason)
        return session

    async def fail_interview(self, session_id: str, reason: str = "") -> InterviewSession:
        """Mark interview as FAILED (unrecoverable error)."""
        session, machine = await self._get_session_and_machine(session_id)

        session.elapsed_seconds += self._lap_timer(session_id)
        await machine.transition(
            InterviewState.FAILED,
            trigger="fail_interview",
            reason=reason or "Unknown error",
        )
        session.state = InterviewState.FAILED
        session.completed_at = datetime.now()
        session.state_history = machine.get_history_dicts()

        await self._cancel_watchdog(session_id)
        logger.error("Interview failed: %s (%s)", session_id, reason)
        return session

    async def reconnect(self, session_id: str) -> InterviewSession:
        """
        Reconnect to an existing active session (e.g., after network drop).
        Restarts the elapsed timer and watchdog.
        """
        session = await self._get_session(session_id)
        if not session.is_active:
            raise SessionNotFound(session_id)

        self._timers[session_id] = time.monotonic()
        if session_id not in self._timeout_tasks or self._timeout_tasks[session_id].done():
            self._timeout_tasks[session_id] = asyncio.create_task(
                self._timeout_watchdog(session_id)
            )

        logger.info("Session reconnected: %s", session_id)
        return session

    async def update_state(
        self,
        session_id: str,
        new_state: InterviewState,
        trigger: str = "",
        reason: str = "",
    ) -> InterviewSession:
        """Update session state via state machine (used by InterviewService)."""
        session, machine = await self._get_session_and_machine(session_id)
        await machine.transition(new_state, trigger=trigger, reason=reason)
        session.state = new_state
        return session

    # ------------------------------------------------------------------ #
    #  Lookup helpers                                                      #
    # ------------------------------------------------------------------ #

    async def get_session(self, session_id: str) -> InterviewSession:
        """Public lookup – raises SessionNotFound if absent."""
        return await self._get_session(session_id)

    async def get_state_machine(self, session_id: str) -> InterviewStateMachine:
        """Return the state machine for a session."""
        if session_id not in self._machines:
            raise SessionNotFound(session_id)
        return self._machines[session_id]

    async def list_active_sessions(self) -> List[str]:
        """Return IDs of all currently active sessions."""
        return [sid for sid, s in self._sessions.items() if s.is_active]

    async def session_count(self) -> int:
        """Total sessions (all states)."""
        return len(self._sessions)

    async def active_session_count(self) -> int:
        """Active sessions count."""
        return len(await self.list_active_sessions())

    # ------------------------------------------------------------------ #
    #  Elapsed time                                                        #
    # ------------------------------------------------------------------ #

    async def get_elapsed_seconds(self, session_id: str) -> float:
        """Accumulated elapsed seconds for a session."""
        session = await self._get_session(session_id)
        lap = self._lap_timer(session_id, peek=True)
        return session.elapsed_seconds + lap

    # ------------------------------------------------------------------ #
    #  Internal helpers                                                    #
    # ------------------------------------------------------------------ #

    async def _get_session(self, session_id: str) -> InterviewSession:
        async with self._lock:
            if session_id not in self._sessions:
                raise SessionNotFound(session_id)
            return self._sessions[session_id]

    async def _get_session_and_machine(
        self, session_id: str
    ) -> tuple[InterviewSession, InterviewStateMachine]:
        session = await self._get_session(session_id)
        machine = self._machines[session_id]
        return session, machine

    def _lap_timer(self, session_id: str, peek: bool = False) -> float:
        """Return seconds since last timer reset; resets unless peek=True."""
        if session_id not in self._timers:
            return 0.0
        now = time.monotonic()
        elapsed = now - self._timers[session_id]
        if not peek:
            self._timers[session_id] = now
        return elapsed

    async def _cancel_watchdog(self, session_id: str) -> None:
        task = self._timeout_tasks.pop(session_id, None)
        if task and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    async def _timeout_watchdog(self, session_id: str) -> None:
        """Watchdog coroutine – auto-completes session when time is up."""
        try:
            timeout_secs = self._config.timeout_minutes * 60
            await asyncio.sleep(timeout_secs)
            logger.warning("Session %s timed out after %ds", session_id, timeout_secs)
            # Attempt graceful completion; fall back to fail
            try:
                await self.complete_interview(session_id)
            except Exception:
                await self.fail_interview(
                    session_id,
                    reason=f"Timeout after {timeout_secs}s",
                )
        except asyncio.CancelledError:
            pass  # Normal cancellation

    def _build_default_topics(self, interview_type: InterviewType) -> List[Topic]:
        """Build a sensible default topic list for the given interview type."""
        topic_map = {
            InterviewType.TECHNICAL: [
                ("introduction", "Introduction", False, 1.0),
                ("experience", "Experience", True, 1.5),
                ("projects", "Projects", True, 1.5),
                ("system_design", "System Design", False, 2.0),
                ("coding", "Coding", False, 2.0),
                ("database", "Database", False, 1.0),
                ("cloud", "Cloud", False, 1.0),
            ],
            InterviewType.HR: [
                ("introduction", "Introduction", True, 1.0),
                ("motivation", "Motivation", True, 1.5),
                ("culture_fit", "Culture Fit", True, 1.5),
                ("career_goals", "Career Goals", True, 1.0),
                ("salary", "Salary Expectations", False, 0.5),
            ],
            InterviewType.BEHAVIORAL: [
                ("introduction", "Introduction", True, 1.0),
                ("leadership", "Leadership", True, 2.0),
                ("conflict", "Conflict Resolution", True, 1.5),
                ("teamwork", "Teamwork", True, 1.5),
                ("achievement", "Achievements", True, 1.5),
            ],
            InterviewType.SYSTEM_DESIGN: [
                ("introduction", "Introduction", True, 0.5),
                ("requirements", "Requirements Gathering", True, 1.5),
                ("high_level", "High-Level Design", True, 2.0),
                ("deep_dive", "Component Deep-Dive", True, 2.0),
                ("trade_offs", "Trade-offs", True, 1.5),
                ("scalability", "Scalability", True, 1.5),
            ],
            InterviewType.CODING: [
                ("introduction", "Introduction", True, 0.5),
                ("problem_solving", "Problem Solving", True, 3.0),
                ("complexity", "Time/Space Complexity", True, 2.0),
                ("optimization", "Optimization", True, 2.0),
            ],
        }
        raw = topic_map.get(interview_type, topic_map[InterviewType.TECHNICAL])
        return [
            Topic(
                name=name,
                display_name=display,
                is_required=required,
                weight=weight,
            )
            for name, display, required, weight in raw
        ]
