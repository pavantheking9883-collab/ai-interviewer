"""
Application Layer Exceptions

These exceptions are specific to the application layer and provide
HTTP-friendly error codes for API responses.
"""

from typing import Any, Optional


class ApplicationException(Exception):
    """Base application exception"""

    def __init__(
        self,
        message: str,
        code: str = "APPLICATION_ERROR",
        status_code: int = 500,
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}


class UnauthorizedException(ApplicationException):
    """Raised when user is not authenticated"""

    def __init__(self, message: str = "Authentication required", details: Optional[dict[str, Any]] = None):
        super().__init__(
            message=message,
            code="UNAUTHORIZED",
            status_code=401,
            details=details,
        )


class ForbiddenException(ApplicationException):
    """Raised when user lacks permission"""

    def __init__(self, message: str = "Permission denied", details: Optional[dict[str, Any]] = None):
        super().__init__(
            message=message,
            code="FORBIDDEN",
            status_code=403,
            details=details,
        )


class NotFoundException(ApplicationException):
    """Raised when resource not found"""

    def __init__(self, resource: str, identifier: Any, details: Optional[dict[str, Any]] = None):
        message = f"{resource} with identifier '{identifier}' not found"
        super().__init__(
            message=message,
            code="NOT_FOUND",
            status_code=404,
            details=details,
        )


class ValidationException(ApplicationException):
    """Raised when validation fails"""

    def __init__(self, message: str, field: Optional[str] = None, details: Optional[dict[str, Any]] = None):
        details = details or {}
        if field:
            details["field"] = field
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            status_code=400,
            details=details,
        )


class ConflictException(ApplicationException):
    """Raised when resource already exists or state conflict"""

    def __init__(self, message: str, details: Optional[dict[str, Any]] = None):
        super().__init__(
            message=message,
            code="CONFLICT",
            status_code=409,
            details=details,
        )


class InvalidStateException(ApplicationException):
    """Raised when operation cannot be performed in current state"""

    def __init__(self, message: str, current_state: str, details: Optional[dict[str, Any]] = None):
        details = details or {}
        details["current_state"] = current_state
        super().__init__(
            message=message,
            code="INVALID_STATE",
            status_code=409,
            details=details,
        )


class ServiceUnavailableException(ApplicationException):
    """Raised when external service is unavailable"""

    def __init__(self, service_name: str, details: Optional[dict[str, Any]] = None):
        message = f"Service '{service_name}' is currently unavailable"
        super().__init__(
            message=message,
            code="SERVICE_UNAVAILABLE",
            status_code=503,
            details=details,
        )


class RateLimitException(ApplicationException):
    """Raised when rate limit is exceeded"""

    def __init__(self, message: str = "Rate limit exceeded", retry_after: Optional[int] = None):
        details = {}
        if retry_after:
            details["retry_after"] = retry_after
        super().__init__(
            message=message,
            code="RATE_LIMIT_EXCEEDED",
            status_code=429,
            details=details,
        )


def map_domain_exception(ex: Exception) -> ApplicationException:
    """
    Map domain exceptions to application exceptions
    
    Args:
        ex: Domain exception
        
    Returns:
        ApplicationException: Mapped application exception
    """
    from app.domain.exceptions import (
        BusinessRuleViolationError,
        DomainException,
        EntityAlreadyExistsError,
        EntityNotFoundError,
        InvalidStateTransitionError,
        ValidationError as DomainValidationError,
    )

    # Map specific domain exceptions
    if isinstance(ex, EntityNotFoundError):
        return NotFoundException(
            resource=ex.entity_type if hasattr(ex, "entity_type") else "Resource",
            identifier=ex.entity_id if hasattr(ex, "entity_id") else "unknown",
        )

    if isinstance(ex, EntityAlreadyExistsError):
        return ConflictException(
            message=str(ex),
            details={"code": ex.code} if hasattr(ex, "code") else None,
        )

    if isinstance(ex, InvalidStateTransitionError):
        return InvalidStateException(
            message=str(ex),
            current_state=ex.current_state if hasattr(ex, "current_state") else "unknown",
        )

    if isinstance(ex, DomainValidationError):
        return ValidationException(
            message=str(ex),
            field=ex.field if hasattr(ex, "field") else None,
        )

    if isinstance(ex, BusinessRuleViolationError):
        return ConflictException(
            message=str(ex),
            details={"code": ex.code} if hasattr(ex, "code") else None,
        )

    if isinstance(ex, DomainException):
        return ApplicationException(
            message=str(ex),
            code=ex.code if hasattr(ex, "code") else "DOMAIN_ERROR",
            status_code=400,
        )

    # Unknown exception
    return ApplicationException(
        message="An unexpected error occurred",
        code="INTERNAL_ERROR",
        status_code=500,
        details={"original_error": str(ex)},
    )
