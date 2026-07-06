"""Difficulty level value object."""
from enum import Enum


class DifficultyLevel(str, Enum):
    """Difficulty level for interview questions."""

    EASY = "EASY"
    MEDIUM = "MEDIUM"
    HARD = "HARD"
    ADAPTIVE = "ADAPTIVE"

    def increase(self) -> "DifficultyLevel":
        """Return the next harder level. Returns HARD if already at maximum."""
        order = [self.EASY, self.MEDIUM, self.HARD]
        idx = order.index(self) if self in order else 1
        return order[min(idx + 1, len(order) - 1)]

    def decrease(self) -> "DifficultyLevel":
        """Return the next easier level. Returns EASY if already at minimum."""
        order = [self.EASY, self.MEDIUM, self.HARD]
        idx = order.index(self) if self in order else 1
        return order[max(idx - 1, 0)]
