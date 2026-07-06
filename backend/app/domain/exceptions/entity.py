"""
Entity Exceptions

Exceptions for entity-related errors.
"""
from uuid import UUID

from app.domain.exceptions.base import DomainException


class EntityNotFoundError(DomainException):
    """Raised when entity is not found in repository."""
    
    def __init__(self, entity_type: str, entity_id: UUID | str) -> None:
        super().__init__(
            f"{entity_type} with ID {entity_id} not found",
            code="ENTITY_NOT_FOUND"
        )
        self.entity_type = entity_type
        self.entity_id = entity_id


class EntityAlreadyExistsError(DomainException):
    """Raised when trying to create entity that already exists."""
    
    def __init__(self, entity_type: str, identifier: str) -> None:
        super().__init__(
            f"{entity_type} with {identifier} already exists",
            code="ENTITY_ALREADY_EXISTS"
        )
        self.entity_type = entity_type
        self.identifier = identifier


class InvalidStateTransitionError(DomainException):
    """Raised when state transition is not allowed."""
    
    def __init__(self, current_state: str, target_state: str, entity_type: str = "Entity") -> None:
        super().__init__(
            f"Cannot transition {entity_type} from {current_state} to {target_state}",
            code="INVALID_STATE_TRANSITION"
        )
        self.current_state = current_state
        self.target_state = target_state
        self.entity_type = entity_type
