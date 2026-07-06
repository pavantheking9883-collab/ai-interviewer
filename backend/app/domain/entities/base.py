"""
Base Entity

Abstract base class for all domain entities.
"""
from abc import ABC
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4


@dataclass(kw_only=True)
class Entity(ABC):
    """
    Base class for all domain entities.
    
    Entities have:
    - Identity (unique ID)
    - Lifecycle (created_at, updated_at)
    - Domain events (collected and dispatched by infrastructure)
    
    Unlike value objects, entities are:
    - Mutable (state can change)
    - Identified by ID (not by attributes)
    - Have lifecycle and history
    """
    
    # Domain events collected during entity lifecycle
    _domain_events: list[Any] = field(default_factory=list, init=False, repr=False)
    
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    version: int = field(default=1)
    
    def __eq__(self, other: object) -> bool:
        """
        Entities are equal if they have the same ID and type.
        
        Args:
            other: Object to compare
            
        Returns:
            True if same entity (same ID and type)
        """
        if not isinstance(other, self.__class__):
            return False
        return self.id == other.id
    
    def __hash__(self) -> int:
        """Hash based on ID for use in sets and dicts."""
        return hash(self.id)
    
    def _mark_updated(self) -> None:
        """Mark entity as updated (updates timestamp and version)."""
        self.updated_at = datetime.now(timezone.utc)
        self.version += 1
    
    def _add_domain_event(self, event: Any) -> None:
        """
        Add domain event to be dispatched.
        
        Args:
            event: Domain event instance
        """
        self._domain_events.append(event)
    
    def _clear_domain_events(self) -> None:
        """Clear collected domain events (called after dispatch)."""
        self._domain_events.clear()
    
    def get_domain_events(self) -> list[Any]:
        """
        Get all domain events collected.
        
        Returns:
            List of domain events
        """
        return self._domain_events.copy()
