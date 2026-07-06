"""
Difficulty Engine - Component 6

Adaptive difficulty management.

Rules:
  - Increase difficulty when the candidate gives strong answers
    (quality ≥ increase_threshold) for N consecutive questions.
  - Decrease difficulty when the candidate struggles
    (quality ≤ decrease_threshold) for N consecutive questions.
  - Never exceed EXPERT; never go below EASY.
"""

from __future__ import annotations

import logging
from collections import deque
from typing import Deque

from .config import get_interview_config
from .models import Difficulty

logger = logging.getLogger(__name__)

_DIFFICULTY_ORDER = [
    Difficulty.EASY,
    Difficulty.MEDIUM,
    Difficulty.HARD,
    Difficulty.EXPERT,
]

_CONSECUTIVE_TO_CHANGE = 2   # answers needed before shifting level


class DifficultyEngine:
    """
    Tracks answer quality scores and adapts the difficulty level.

    answer_quality is a float in [0, 1] provided by the orchestration
    layer (sourced from the LLM response or a downstream evaluator).
    """

    def __init__(
        self,
        initial: Difficulty = Difficulty.MEDIUM,
        adaptive: bool = True,
    ) -> None:
        self._config = get_interview_config()
        self._current = initial
        self._adaptive = adaptive
        self._window: Deque[float] = deque(maxlen=_CONSECUTIVE_TO_CHANGE)
        self._history: list[dict] = []

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    @property
    def current(self) -> Difficulty:
        """Current difficulty level."""
        return self._current

    async def record_answer_quality(self, quality: float) -> Difficulty:
        """
        Record the quality of the last answer and possibly adapt difficulty.

        Args:
            quality: Float in [0.0, 1.0] representing answer quality.

        Returns:
            The (possibly new) difficulty level.
        """
        if not self._adaptive:
            return self._current

        quality = max(0.0, min(1.0, quality))
        self._window.append(quality)

        old_level = self._current

        if len(self._window) == _CONSECUTIVE_TO_CHANGE:
            avg = sum(self._window) / len(self._window)

            if avg >= self._config.difficulty_increase_threshold:
                self._increase()
            elif avg <= self._config.difficulty_decrease_threshold:
                self._decrease()

        if self._current != old_level:
            self._history.append({
                "from": old_level.value,
                "to": self._current.value,
                "trigger_avg": sum(self._window) / max(len(self._window), 1),
            })
            logger.info(
                "Difficulty adapted: %s → %s",
                old_level.value,
                self._current.value,
            )

        return self._current

    async def set_difficulty(self, level: Difficulty) -> None:
        """Manually override current difficulty."""
        old = self._current
        self._current = level
        self._window.clear()
        logger.info("Difficulty manually set: %s → %s", old.value, level.value)

    def get_history(self) -> list[dict]:
        """Return the full difficulty change history."""
        return list(self._history)

    def summary(self) -> dict:
        return {
            "current": self._current.value,
            "adaptive": self._adaptive,
            "changes": len(self._history),
            "numeric_level": Difficulty.numeric(self._current),
        }

    # ------------------------------------------------------------------ #
    #  Private                                                             #
    # ------------------------------------------------------------------ #

    def _increase(self) -> None:
        idx = _DIFFICULTY_ORDER.index(self._current)
        if idx < len(_DIFFICULTY_ORDER) - 1:
            self._current = _DIFFICULTY_ORDER[idx + 1]
            self._window.clear()

    def _decrease(self) -> None:
        idx = _DIFFICULTY_ORDER.index(self._current)
        if idx > 0:
            self._current = _DIFFICULTY_ORDER[idx - 1]
            self._window.clear()
