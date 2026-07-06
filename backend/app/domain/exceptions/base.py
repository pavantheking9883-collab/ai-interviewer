"""
Base Domain Exception

Root exception for all domain-specific exceptions.
"""


class DomainException(Exception):
    """
    Base class for all domain exceptions.
    
    All domain-specific exceptions should inherit from this class.
    This allows catching all domain errors with a single except clause.
    """
    
    def __init__(self, message: str, code: str | None = None) -> None:
        """
        Initialize domain exception.
        
        Args:
            message: Human-readable error message
            code: Optional error code for programmatic handling
        """
        self.message = message
        self.code = code or self.__class__.__name__
        super().__init__(self.message)
    
    def __str__(self) -> str:
        """Return error message."""
        return self.message
    
    def __repr__(self) -> str:
        """Return representation."""
        return f"{self.__class__.__name__}('{self.message}', code='{self.code}')"
