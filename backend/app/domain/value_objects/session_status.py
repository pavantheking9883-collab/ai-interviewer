"""Session status value object."""
from enum import Enum


class SessionStatus(str, Enum):
    """Lifecycle states of an interview session."""

    PENDING = "PENDING"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    COMPLETING = "COMPLETING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    ABANDONED = "ABANDONED"

    @property
    def is_terminal(self) -> bool:
        """True if the session cannot transition further."""
        return self in (self.COMPLETED, self.FAILED, self.ABANDONED)

    @property
    def is_active_or_paused(self) -> bool:
        """True if the session is in a state that allows turns."""
        return self in (self.ACTIVE, self.PAUSED)
