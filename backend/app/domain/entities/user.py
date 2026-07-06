"""
User Entity

Represents a user in the system with authentication and profile.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domain.entities.base import Entity
from app.domain.value_objects import Email, UserRole
from app.domain.exceptions import BusinessRuleViolationError


@dataclass
class User(Entity):
    """
    User domain entity.
    
    Represents a user with authentication credentials and profile information.
    
    Business Rules:
    - Email must be unique across system
    - Password must be hashed before storage
    - Users can be activated/deactivated
    - Users can verify their email
    - Admins have elevated permissions
    """
    
    email: Email
    hashed_password: str
    role: UserRole
    full_name: str | None = None
    is_active: bool = True
    is_verified: bool = False
    last_login_at: datetime | None = None
    
    def __post_init__(self) -> None:
        """Validate user on creation."""
        if not isinstance(self.email, Email):
            raise TypeError(f"Email must be Email value object, got {type(self.email)}")
        
        if not isinstance(self.role, UserRole):
            raise TypeError(f"Role must be UserRole enum, got {type(self.role)}")
        
        if not self.hashed_password:
            raise ValueError("Hashed password cannot be empty")
        
        # Password should already be hashed (starts with $ for bcrypt)
        if not self.hashed_password.startswith("$"):
            raise ValueError(
                "Password must be hashed before creating User entity. "
                "Use Password value object for validation, then hash it."
            )
    
    def activate(self) -> None:
        """
        Activate user account.
        
        Raises:
            BusinessRuleViolationError: If user is already active
        """
        if self.is_active:
            raise BusinessRuleViolationError(
                f"User {self.email} is already active",
                rule_name="USER_ALREADY_ACTIVE"
            )
        
        self.is_active = True
        self._mark_updated()
        
        # Emit domain event
        from app.domain.events.user_events import UserActivated
        self._add_domain_event(UserActivated(
            user_id=self.id,
            email=str(self.email)
        ))
    
    def deactivate(self) -> None:
        """
        Deactivate user account.
        
        Raises:
            BusinessRuleViolationError: If user is already inactive
        """
        if not self.is_active:
            raise BusinessRuleViolationError(
                f"User {self.email} is already inactive",
                rule_name="USER_ALREADY_INACTIVE"
            )
        
        self.is_active = False
        self._mark_updated()
    
    def verify_email(self) -> None:
        """
        Mark email as verified.
        
        Raises:
            BusinessRuleViolationError: If email already verified
        """
        if self.is_verified:
            raise BusinessRuleViolationError(
                f"Email {self.email} is already verified",
                rule_name="EMAIL_ALREADY_VERIFIED"
            )
        
        self.is_verified = True
        self._mark_updated()
        
        # Emit domain event
        from app.domain.events.user_events import UserEmailVerified
        self._add_domain_event(UserEmailVerified(
            user_id=self.id,
            email=str(self.email)
        ))
    
    def record_login(self) -> None:
        """Record successful login timestamp."""
        self.last_login_at = datetime.now(timezone.utc)
        self._mark_updated()
    
    def update_profile(self, full_name: str | None = None) -> None:
        """
        Update user profile information.
        
        Args:
            full_name: New full name (optional)
        """
        if full_name is not None:
            if not full_name.strip():
                raise ValueError("Full name cannot be empty string")
            self.full_name = full_name.strip()
        
        self._mark_updated()
    
    def change_password(self, new_hashed_password: str) -> None:
        """
        Change user password.
        
        Args:
            new_hashed_password: New hashed password
            
        Raises:
            ValueError: If password is not hashed
        """
        if not new_hashed_password or not new_hashed_password.startswith("$"):
            raise ValueError("Password must be hashed")
        
        self.hashed_password = new_hashed_password
        self._mark_updated()
    
    def can_take_interviews(self) -> bool:
        """Check if user can take interviews."""
        return self.is_active and self.role.can_take_interviews()
    
    def has_admin_privileges(self) -> bool:
        """Check if user has admin privileges."""
        return self.is_active and self.role.has_admin_access()
    
    def __str__(self) -> str:
        """Return string representation."""
        return f"User({self.email}, {self.role})"
    
    def __repr__(self) -> str:
        """Return representation."""
        return (
            f"User(id={self.id}, email={self.email}, "
            f"role={self.role}, is_active={self.is_active})"
        )
