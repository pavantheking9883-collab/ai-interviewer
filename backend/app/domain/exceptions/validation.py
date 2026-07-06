"""
Validation Exceptions

Exceptions for validation errors in value objects and entities.
"""
from app.domain.exceptions.base import DomainException


class ValidationError(DomainException):
    """Base class for validation errors."""
    
    def __init__(self, message: str, field: str | None = None) -> None:
        """
        Initialize validation error.
        
        Args:
            message: Error message
            field: Optional field name that failed validation
        """
        self.field = field
        super().__init__(message, code="VALIDATION_ERROR")


class InvalidEmailError(ValidationError):
    """Raised when email format is invalid."""
    
    def __init__(self, email: str) -> None:
        super().__init__(
            f"Invalid email format: {email}",
            field="email"
        )
        self.email = email


class InvalidPasswordError(ValidationError):
    """Raised when password doesn't meet requirements."""
    
    def __init__(self, reason: str) -> None:
        super().__init__(
            f"Invalid password: {reason}",
            field="password"
        )
        self.reason = reason


class InvalidScoreError(ValidationError):
    """Raised when score is out of valid range."""
    
    def __init__(self, score: float, min_value: float = 0, max_value: float = 100) -> None:
        super().__init__(
            f"Score {score} is out of valid range [{min_value}, {max_value}]",
            field="score"
        )
        self.score = score
        self.min_value = min_value
        self.max_value = max_value
