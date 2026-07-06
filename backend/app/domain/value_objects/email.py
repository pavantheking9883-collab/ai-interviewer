"""
Email Value Object

Represents a valid email address with validation.
"""
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Email:
    """
    Immutable email address value object.
    
    Ensures email is valid according to RFC 5322 (simplified).
    
    Examples:
        >>> email = Email("user@example.com")
        >>> str(email)
        'user@example.com'
        
        >>> Email("invalid")  # Raises ValueError
    """
    
    value: str
    
    # RFC 5322 simplified pattern
    _EMAIL_PATTERN = re.compile(
        r"^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+"
        r"@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
        r"(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$"
    )
    
    def __post_init__(self) -> None:
        """Validate email format on creation."""
        if not self.value:
            raise ValueError("Email cannot be empty")
        
        if not isinstance(self.value, str):
            raise TypeError(f"Email must be a string, got {type(self.value)}")
        
        # Normalize
        normalized = self.value.strip().lower()
        
        if len(normalized) > 254:  # RFC 5321
            raise ValueError("Email is too long (max 254 characters)")
        
        if not self._EMAIL_PATTERN.match(normalized):
            raise ValueError(f"Invalid email format: {self.value}")
        
        # Use object.__setattr__ since dataclass is frozen
        object.__setattr__(self, "value", normalized)
    
    def __str__(self) -> str:
        """Return email as string."""
        return self.value
    
    def __repr__(self) -> str:
        """Return representation."""
        return f"Email('{self.value}')"
    
    @property
    def local_part(self) -> str:
        """Get local part (before @)."""
        return self.value.split("@")[0]
    
    @property
    def domain(self) -> str:
        """Get domain part (after @)."""
        return self.value.split("@")[1]
    
    @classmethod
    def is_valid(cls, value: str) -> bool:
        """
        Check if string is valid email without raising exception.
        
        Args:
            value: String to validate
            
        Returns:
            True if valid email, False otherwise
        """
        try:
            cls(value)
            return True
        except (ValueError, TypeError):
            return False
