"""
Duration Value Object

Represents a time duration with validation and formatting.
"""
from dataclasses import dataclass
from datetime import timedelta


@dataclass(frozen=True)
class Duration:
    """
    Immutable duration value object.
    
    Represents a time duration in seconds with helpful formatting methods.
    
    Examples:
        >>> duration = Duration(3665)  # 1 hour, 1 minute, 5 seconds
        >>> duration.seconds
        3665
        >>> duration.formatted
        '01:01:05'
        >>> duration.human_readable
        '1 hour, 1 minute, 5 seconds'
        
        >>> Duration(-10)  # Raises ValueError
    """
    
    seconds: int
    
    def __post_init__(self) -> None:
        """Validate duration on creation."""
        if not isinstance(self.seconds, int):
            raise TypeError(f"Duration must be integer seconds, got {type(self.seconds)}")
        
        if self.seconds < 0:
            raise ValueError(f"Duration cannot be negative: {self.seconds}")
    
    def __str__(self) -> str:
        """Return formatted duration (HH:MM:SS)."""
        return self.formatted
    
    def __repr__(self) -> str:
        """Return representation."""
        return f"Duration({self.seconds})"
    
    @property
    def formatted(self) -> str:
        """
        Get duration as formatted string (HH:MM:SS).
        
        Returns:
            String in format "HH:MM:SS"
        """
        hours = self.seconds // 3600
        minutes = (self.seconds % 3600) // 60
        seconds = self.seconds % 60
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    
    @property
    def human_readable(self) -> str:
        """
        Get duration as human-readable string.
        
        Returns:
            String like "1 hour, 5 minutes, 30 seconds"
        """
        if self.seconds == 0:
            return "0 seconds"
        
        parts = []
        
        hours = self.seconds // 3600
        if hours > 0:
            parts.append(f"{hours} hour{'s' if hours != 1 else ''}")
        
        minutes = (self.seconds % 3600) // 60
        if minutes > 0:
            parts.append(f"{minutes} minute{'s' if minutes != 1 else ''}")
        
        seconds = self.seconds % 60
        if seconds > 0:
            parts.append(f"{seconds} second{'s' if seconds != 1 else ''}")
        
        return ", ".join(parts)
    
    @property
    def minutes(self) -> float:
        """Get duration in minutes (with decimals)."""
        return self.seconds / 60
    
    @property
    def hours(self) -> float:
        """Get duration in hours (with decimals)."""
        return self.seconds / 3600
    
    @property
    def timedelta(self) -> timedelta:
        """Convert to Python timedelta."""
        return timedelta(seconds=self.seconds)
    
    def __lt__(self, other: "Duration") -> bool:
        """Compare durations."""
        if not isinstance(other, Duration):
            return NotImplemented
        return self.seconds < other.seconds
    
    def __le__(self, other: "Duration") -> bool:
        """Compare durations."""
        if not isinstance(other, Duration):
            return NotImplemented
        return self.seconds <= other.seconds
    
    def __gt__(self, other: "Duration") -> bool:
        """Compare durations."""
        if not isinstance(other, Duration):
            return NotImplemented
        return self.seconds > other.seconds
    
    def __ge__(self, other: "Duration") -> bool:
        """Compare durations."""
        if not isinstance(other, Duration):
            return NotImplemented
        return self.seconds >= other.seconds
    
    def __add__(self, other: "Duration") -> "Duration":
        """Add two durations."""
        if not isinstance(other, Duration):
            return NotImplemented
        return Duration(self.seconds + other.seconds)
    
    def __sub__(self, other: "Duration") -> "Duration":
        """Subtract two durations."""
        if not isinstance(other, Duration):
            return NotImplemented
        result = self.seconds - other.seconds
        if result < 0:
            raise ValueError("Resulting duration would be negative")
        return Duration(result)
    
    @classmethod
    def from_minutes(cls, minutes: int) -> "Duration":
        """
        Create duration from minutes.
        
        Args:
            minutes: Number of minutes
            
        Returns:
            Duration instance
        """
        if not isinstance(minutes, int):
            raise TypeError(f"Minutes must be integer, got {type(minutes)}")
        if minutes < 0:
            raise ValueError(f"Minutes cannot be negative: {minutes}")
        return cls(minutes * 60)
    
    @classmethod
    def from_hours(cls, hours: int) -> "Duration":
        """
        Create duration from hours.
        
        Args:
            hours: Number of hours
            
        Returns:
            Duration instance
        """
        if not isinstance(hours, int):
            raise TypeError(f"Hours must be integer, got {type(hours)}")
        if hours < 0:
            raise ValueError(f"Hours cannot be negative: {hours}")
        return cls(hours * 3600)
    
    @classmethod
    def from_timedelta(cls, td: timedelta) -> "Duration":
        """
        Create duration from Python timedelta.
        
        Args:
            td: timedelta instance
            
        Returns:
            Duration instance
        """
        if not isinstance(td, timedelta):
            raise TypeError(f"Expected timedelta, got {type(td)}")
        total_seconds = int(td.total_seconds())
        if total_seconds < 0:
            raise ValueError("Timedelta cannot be negative")
        return cls(total_seconds)
