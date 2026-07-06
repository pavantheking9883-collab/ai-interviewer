"""Fast path command value object."""
from enum import Enum


class FastPathCommand(str, Enum):
    """Voice commands handled by the Fast Path layer without LLM invocation."""

    REPEAT = "REPEAT"
    PAUSE = "PAUSE"
    RESUME = "RESUME"
    NEXT = "NEXT"
    VOLUME_UP = "VOLUME_UP"
    VOLUME_DOWN = "VOLUME_DOWN"
    HELP = "HELP"
    REPLAY = "REPLAY"
