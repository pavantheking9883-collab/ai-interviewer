"""
User Domain Events

Events related to user lifecycle and actions.
"""
from dataclasses import dataclass, field
from uuid import UUID, uuid4

from app.domain.events.base import DomainEvent


@dataclass(frozen=True)
class UserRegistered(DomainEvent):
    """
    Event raised when a new user registers.
    
    Attributes:
        email: User's email address
        role: User's role (candidate, admin)
        user_id: ID of the newly registered user
    """
    email: str = ""
    role: str = ""
    user_id: UUID = field(default_factory=uuid4)


@dataclass(frozen=True)
class UserActivated(DomainEvent):
    """
    Event raised when a user account is activated.
    
    Attributes:
        email: User's email address
        user_id: ID of the activated user
    """
    email: str = ""
    user_id: UUID = field(default_factory=uuid4)


@dataclass(frozen=True)
class UserDeactivated(DomainEvent):
    """
    Event raised when a user account is deactivated.
    
    Attributes:
        email: User's email address
        user_id: ID of the deactivated user
        reason: Optional reason for deactivation
    """
    email: str = ""
    user_id: UUID = field(default_factory=uuid4)
    reason: str | None = None


@dataclass(frozen=True)
class UserEmailVerified(DomainEvent):
    """
    Event raised when a user verifies their email.
    
    Attributes:
        email: Verified email address
        user_id: ID of the user
    """
    email: str = ""
    user_id: UUID = field(default_factory=uuid4)


@dataclass(frozen=True)
class UserLoggedIn(DomainEvent):
    """
    Event raised when a user logs in successfully.
    
    Attributes:
        email: User's email address
        user_id: ID of the user
        ip_address: Optional IP address of login
    """
    email: str = ""
    user_id: UUID = field(default_factory=uuid4)
    ip_address: str | None = None


@dataclass(frozen=True)
class UserPasswordChanged(DomainEvent):
    """
    Event raised when a user changes their password.
    
    Attributes:
        email: User's email address
        user_id: ID of the user
    """
    email: str = ""
    user_id: UUID = field(default_factory=uuid4)


@dataclass(frozen=True)
class UserProfileUpdated(DomainEvent):
    """
    Event raised when a user updates their profile.
    
    Attributes:
        email: User's email address
        updated_fields: List of updated field names
        user_id: ID of the user
    """
    email: str = ""
    updated_fields: list[str] = field(default_factory=list)
    user_id: UUID = field(default_factory=uuid4)
