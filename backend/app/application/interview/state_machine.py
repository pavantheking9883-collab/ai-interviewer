"""
Interview State Machine - Component 2

Manages all interview state transitions with full validation.
Rejects invalid transitions. Stores complete transition history.

States:
  CREATED → INITIALIZING → WAITING_FOR_CANDIDATE
  → ASKING_QUESTION → LISTENING → PROCESSING
  → FOLLOW_UP | NEXT_TOPIC | EVALUATING | COMPLETED
  → CANCELLED | FAILED (from any active state)
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, FrozenSet, List, Optional, Set, Tuple

from .models import InterviewState
from .exceptions import InvalidStateTransition

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Allowed transition map  {from_state: {valid_to_states}}
# ---------------------------------------------------------------------------
_TRANSITIONS: Dict[InterviewState, FrozenSet[InterviewState]] = {
    InterviewState.CREATED: frozenset({
        InterviewState.INITIALIZING,
        InterviewState.CANCELLED,
    }),
    InterviewState.INITIALIZING: frozenset({
        InterviewState.WAITING_FOR_CANDIDATE,
        InterviewState.FAILED,
        InterviewState.CANCELLED,
    }),
    InterviewState.WAITING_FOR_CANDIDATE: frozenset({
        InterviewState.ASKING_QUESTION,
        InterviewState.CANCELLED,
        InterviewState.FAILED,
    }),
    InterviewState.ASKING_QUESTION: frozenset({
        InterviewState.LISTENING,
        InterviewState.CANCELLED,
        InterviewState.FAILED,
    }),
    InterviewState.LISTENING: frozenset({
        InterviewState.PROCESSING,
        InterviewState.ASKING_QUESTION,   # Re-ask on silence timeout
        InterviewState.CANCELLED,
        InterviewState.FAILED,
    }),
    InterviewState.PROCESSING: frozenset({
        InterviewState.FOLLOW_UP,
        InterviewState.NEXT_TOPIC,
        InterviewState.EVALUATING,
        InterviewState.ASKING_QUESTION,
        InterviewState.COMPLETED,
        InterviewState.CANCELLED,
        InterviewState.FAILED,
    }),
    InterviewState.FOLLOW_UP: frozenset({
        InterviewState.ASKING_QUESTION,
        InterviewState.NEXT_TOPIC,
        InterviewState.CANCELLED,
        InterviewState.FAILED,
    }),
    InterviewState.NEXT_TOPIC: frozenset({
        InterviewState.ASKING_QUESTION,
        InterviewState.COMPLETED,
        InterviewState.CANCELLED,
        InterviewState.FAILED,
    }),
    InterviewState.EVALUATING: frozenset({
        InterviewState.NEXT_TOPIC,
        InterviewState.COMPLETED,
        InterviewState.CANCELLED,
        InterviewState.FAILED,
    }),
    InterviewState.COMPLETED: frozenset(),          # Terminal
    InterviewState.CANCELLED: frozenset(),          # Terminal
    InterviewState.FAILED: frozenset(),             # Terminal
}

# States from which interview can still progress
_ACTIVE_STATES: FrozenSet[InterviewState] = frozenset({
    InterviewState.INITIALIZING,
    InterviewState.WAITING_FOR_CANDIDATE,
    InterviewState.ASKING_QUESTION,
    InterviewState.LISTENING,
    InterviewState.PROCESSING,
    InterviewState.FOLLOW_UP,
    InterviewState.NEXT_TOPIC,
    InterviewState.EVALUATING,
})


@dataclass
class StateTransition:
    """Records a single state transition."""

    from_state: InterviewState
    to_state: InterviewState
    trigger: str = ""
    reason: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "from_state": self.from_state.value,
            "to_state": self.to_state.value,
            "trigger": self.trigger,
            "reason": self.reason,
            "timestamp": self.timestamp.isoformat(),
        }


class InterviewStateMachine:
    """
    Thread-safe interview state machine.

    Validates every transition, stores full history, and exposes
    helper predicates so the rest of the orchestration layer
    can query what actions are currently allowed.
    """

    def __init__(
        self,
        session_id: str,
        initial_state: InterviewState = InterviewState.CREATED,
    ) -> None:
        self._session_id = session_id
        self._state = initial_state
        self._history: List[StateTransition] = []
        self._lock = asyncio.Lock()

        logger.debug("StateMachine created for session %s (state=%s)",
                     session_id, initial_state.value)

    # -----------------------------------------------------------------------
    # Public API
    # -----------------------------------------------------------------------

    @property
    def state(self) -> InterviewState:
        """Current state (read-only)."""
        return self._state

    @property
    def is_active(self) -> bool:
        """True when the interview can still progress."""
        return self._state in _ACTIVE_STATES

    @property
    def is_terminal(self) -> bool:
        """True once completed / cancelled / failed."""
        return self._state not in _ACTIVE_STATES and self._state != InterviewState.CREATED

    async def transition(
        self,
        to_state: InterviewState,
        trigger: str = "",
        reason: str = "",
        metadata: dict | None = None,
    ) -> InterviewState:
        """
        Attempt a state transition.

        Args:
            to_state:  Target state.
            trigger:   Name of the code path that triggered this.
            reason:    Human-readable reason (for logs / history).
            metadata:  Optional extra context stored in history.

        Returns:
            The new (current) state after transition.

        Raises:
            InvalidStateTransition: If the transition is not permitted.
        """
        async with self._lock:
            allowed = _TRANSITIONS.get(self._state, frozenset())

            if to_state not in allowed:
                raise InvalidStateTransition(
                    from_state=self._state.value,
                    to_state=to_state.value,
                    session_id=self._session_id,
                )

            transition = StateTransition(
                from_state=self._state,
                to_state=to_state,
                trigger=trigger,
                reason=reason,
                metadata=metadata or {},
            )
            self._history.append(transition)
            old_state = self._state
            self._state = to_state

            logger.info(
                "Session %s: %s → %s [%s]",
                self._session_id,
                old_state.value,
                to_state.value,
                trigger or "manual",
            )
            return self._state

    async def can_transition(self, to_state: InterviewState) -> bool:
        """Return True if the transition would be valid right now."""
        async with self._lock:
            return to_state in _TRANSITIONS.get(self._state, frozenset())

    async def get_allowed_transitions(self) -> FrozenSet[InterviewState]:
        """Return all states reachable from the current state."""
        async with self._lock:
            return _TRANSITIONS.get(self._state, frozenset())

    def get_history(self) -> List[StateTransition]:
        """Return full transition history (newest last)."""
        return list(self._history)

    def get_history_dicts(self) -> List[dict]:
        """Return history as plain dicts (for serialisation)."""
        return [t.to_dict() for t in self._history]

    def time_in_current_state(self) -> float:
        """Seconds spent in current state."""
        if not self._history:
            return 0.0
        last = self._history[-1]
        return (datetime.now() - last.timestamp).total_seconds()

    def __repr__(self) -> str:  # pragma: no cover
        return (f"InterviewStateMachine(session={self._session_id!r}, "
                f"state={self._state.value!r}, "
                f"transitions={len(self._history)})")
