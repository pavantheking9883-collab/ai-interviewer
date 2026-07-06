"""
LLM Exceptions

Custom exception hierarchy for LLM layer.
Provides detailed error information for handling and recovery.
"""


class LLMException(Exception):
    """Base exception for LLM layer."""

    def __init__(
        self,
        error_code: str,
        error_message: str,
        is_retryable: bool = False,
        details: dict = None,
    ):
        self.error_code = error_code
        self.error_message = error_message
        self.is_retryable = is_retryable
        self.details = details or {}
        super().__init__(error_message)

    def __str__(self) -> str:
        """String representation."""
        return f"LLMException({self.error_code}): {self.error_message}"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "error_code": self.error_code,
            "error_message": self.error_message,
            "is_retryable": self.is_retryable,
            "details": self.details,
        }


class ProviderError(LLMException):
    """Provider-related error."""

    def __init__(
        self,
        provider: str,
        error_message: str,
        is_retryable: bool = True,
        details: dict = None,
    ):
        self.provider = provider
        super().__init__(
            error_code="PROVIDER_ERROR",
            error_message=f"Provider {provider} error: {error_message}",
            is_retryable=is_retryable,
            details=details or {},
        )


class RateLimitError(LLMException):
    """Rate limit exceeded."""

    def __init__(
        self,
        provider: str,
        reset_time: int,
        details: dict = None,
    ):
        self.provider = provider
        self.reset_time = reset_time
        super().__init__(
            error_code="RATE_LIMIT",
            error_message=f"Rate limit exceeded for {provider}. Reset in {reset_time}s",
            is_retryable=True,
            details=details or {"reset_time": reset_time},
        )


class TimeoutError(LLMException):
    """Request timeout."""

    def __init__(
        self,
        provider: str,
        timeout_seconds: float,
        details: dict = None,
    ):
        self.provider = provider
        self.timeout_seconds = timeout_seconds
        super().__init__(
            error_code="TIMEOUT",
            error_message=f"Request to {provider} timed out after {timeout_seconds}s",
            is_retryable=True,
            details=details or {"timeout_seconds": timeout_seconds},
        )


class ValidationError(LLMException):
    """Response validation error."""

    def __init__(
        self,
        error_message: str,
        validation_errors: list = None,
        details: dict = None,
    ):
        self.validation_errors = validation_errors or []
        super().__init__(
            error_code="VALIDATION_FAILED",
            error_message=error_message,
            is_retryable=False,
            details=details or {},
        )


class SafetyError(LLMException):
    """Safety check failed."""

    def __init__(
        self,
        error_message: str,
        safety_type: str = "unknown",
        details: dict = None,
    ):
        self.safety_type = safety_type
        super().__init__(
            error_code="SAFETY_FAILED",
            error_message=f"Safety check failed ({safety_type}): {error_message}",
            is_retryable=False,
            details=details or {"safety_type": safety_type},
        )


class ConfigurationError(LLMException):
    """Configuration error."""

    def __init__(
        self,
        error_message: str,
        details: dict = None,
    ):
        super().__init__(
            error_code="CONFIG_ERROR",
            error_message=error_message,
            is_retryable=False,
            details=details or {},
        )


class CircuitBreakerOpen(LLMException):
    """Circuit breaker is open."""

    def __init__(
        self,
        provider: str,
        reset_time: float,
        details: dict = None,
    ):
        self.provider = provider
        self.reset_time = reset_time
        super().__init__(
            error_code="CIRCUIT_BREAKER_OPEN",
            error_message=f"Circuit breaker open for {provider}. Try again in {reset_time}s",
            is_retryable=True,
            details=details or {"reset_time": reset_time},
        )
