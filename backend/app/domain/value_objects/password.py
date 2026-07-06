"""
Password Value Object

Represents a password with strength validation.
"""
import re
from dataclasses import dataclass
from enum import Enum


class PasswordStrength(Enum):
    """Password strength levels."""
    WEAK = "weak"
    MEDIUM = "medium"
    STRONG = "strong"


@dataclass(frozen=True)
class Password:
    """
    Immutable password value object with strength validation.
    
    Requirements:
    - Minimum 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    - At least one special character
    
    Note: This stores the plain password for validation.
    Always hash before storing to database.
    
    Examples:
        >>> pwd = Password("SecureP@ss123")
        >>> pwd.strength
        PasswordStrength.STRONG
        
        >>> Password("weak")  # Raises ValueError
    """
    
    value: str
    
    MIN_LENGTH = 8
    MAX_LENGTH = 128
    
    def __post_init__(self) -> None:
        """Validate password strength on creation."""
        if not self.value:
            raise ValueError("Password cannot be empty")
        
        if not isinstance(self.value, str):
            raise TypeError(f"Password must be a string, got {type(self.value)}")
        
        if len(self.value) < self.MIN_LENGTH:
            raise ValueError(f"Password must be at least {self.MIN_LENGTH} characters")
        
        if len(self.value) > self.MAX_LENGTH:
            raise ValueError(f"Password must not exceed {self.MAX_LENGTH} characters")
        
        # Check complexity
        has_upper = bool(re.search(r"[A-Z]", self.value))
        has_lower = bool(re.search(r"[a-z]", self.value))
        has_digit = bool(re.search(r"\d", self.value))
        has_special = bool(re.search(r"[!@#$%^&*(),.?\":{}|<>]", self.value))
        
        if not (has_upper and has_lower and has_digit and has_special):
            raise ValueError(
                "Password must contain at least one uppercase letter, "
                "one lowercase letter, one digit, and one special character"
            )
    
    def __str__(self) -> str:
        """Return masked password for security."""
        return "***" + self.value[-2:] if len(self.value) > 2 else "***"
    
    def __repr__(self) -> str:
        """Return representation without revealing password."""
        return f"Password('***')"
    
    @property
    def strength(self) -> PasswordStrength:
        """
        Calculate password strength.
        
        Returns:
            PasswordStrength enum value
        """
        score = 0
        
        # Length score
        if len(self.value) >= 12:
            score += 2
        elif len(self.value) >= 10:
            score += 1
        
        # Complexity score
        if re.search(r"[A-Z]", self.value):
            score += 1
        if re.search(r"[a-z]", self.value):
            score += 1
        if re.search(r"\d", self.value):
            score += 1
        if re.search(r"[!@#$%^&*(),.?\":{}|<>]", self.value):
            score += 1
        
        # Character variety
        unique_chars = len(set(self.value))
        if unique_chars >= 10:
            score += 1
        
        # Classify strength
        if score >= 6:
            return PasswordStrength.STRONG
        elif score >= 4:
            return PasswordStrength.MEDIUM
        else:
            return PasswordStrength.WEAK
    
    @classmethod
    def is_valid(cls, value: str) -> bool:
        """
        Check if string is valid password without raising exception.
        
        Args:
            value: String to validate
            
        Returns:
            True if valid password, False otherwise
        """
        try:
            cls(value)
            return True
        except (ValueError, TypeError):
            return False
