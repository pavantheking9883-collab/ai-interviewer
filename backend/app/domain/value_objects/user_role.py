"""
UserRole Value Object

Represents user roles in the system.
"""
from enum import Enum


class UserRole(Enum):
    """
    User roles with specific permissions.
    
    CANDIDATE: Regular user who takes interviews
    ADMIN: System administrator with full access
    """
    CANDIDATE = "candidate"
    ADMIN = "admin"
    
    def __str__(self) -> str:
        """Return role as string."""
        return self.value
    
    @property
    def display_name(self) -> str:
        """Get human-readable role name."""
        return self.value.replace("_", " ").title()
    
    def has_admin_access(self) -> bool:
        """Check if role has admin privileges."""
        return self == UserRole.ADMIN
    
    def can_take_interviews(self) -> bool:
        """Check if role can take interviews."""
        return self in {UserRole.CANDIDATE, UserRole.ADMIN}
    
    def can_manage_users(self) -> bool:
        """Check if role can manage users."""
        return self == UserRole.ADMIN
    
    @classmethod
    def from_string(cls, value: str) -> "UserRole":
        """
        Create UserRole from string value.
        
        Args:
            value: String representation
            
        Returns:
            UserRole enum
            
        Raises:
            ValueError: If value is not valid role
        """
        value_lower = value.lower().strip()
        for role in cls:
            if role.value == value_lower:
                return role
        raise ValueError(
            f"Invalid role: {value}. Valid roles: {', '.join([r.value for r in cls])}"
        )
