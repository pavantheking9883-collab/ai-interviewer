"""Emotion signal value object."""
from enum import Enum


class EmotionSignal(str, Enum):
    """Dominant emotional state detected in a candidate's answer."""

    CONFIDENT = "CONFIDENT"
    NERVOUS = "NERVOUS"
    EXCITED = "EXCITED"
    CONFUSED = "CONFUSED"
    FRUSTRATED = "FRUSTRATED"
    NEUTRAL = "NEUTRAL"
