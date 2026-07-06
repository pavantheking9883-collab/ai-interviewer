"""
Base Domain Event

Abstract base class for all domain events.
"""
from abc import ABC
from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4


@dataclass(frozen=True)
class DomainEvent(ABC):
    """
    Base class for all domain events.
    
    Domain events are:
    - Immutable (frozen dataclass)
    - Named in past tense (UserRegistered, not RegisterUser)
    - Capture what happened, not what should happen
    - Include relevant data for event handlers
    - Have unique event ID and timestamp
    
    Attributes:
        event_id: Unique identifier for this event instance
        occurred_at: When the event occurred
        aggregate_id: ID of the entity that raised the event (optional)
    """
    
    event_id: UUID = field(default_factory=uuid4)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    aggregate_id: UUID | None = None
    
    @property
    def event_type(self) -> str:
        """Get event type name."""
        return self.__class__.__name__
    
    def to_dict(self) -> dict:
        """
        Convert event to dictionary for serialization.
        
        Returns:
            Dictionary representation of event
        """
        data = {
            "event_id": str(self.event_id),
            "event_type": self.event_type,
            "occurred_at": self.occurred_at.isoformat(),
        }
        
        if self.aggregate_id:
            data["aggregate_id"] = str(self.aggregate_id)
        
        # Add all other fields
        for key, value in self.__dict__.items():
            if key not in {"event_id", "occurred_at", "aggregate_id"}:
                if isinstance(value, UUID):
                    data[key] = str(value)
                elif isinstance(value, datetime):
                    data[key] = value.isoformat()
                else:
                    data[key] = value
        
        return data
    
    def __str__(self) -> str:
        """Return string representation."""
        return f"{self.event_type}(id={self.event_id})"
    
    def __repr__(self) -> str:
        """Return detailed representation."""
        return (
            f"{self.event_type}(event_id={self.event_id}, "
            f"occurred_at={self.occurred_at.isoformat()})"
        )
