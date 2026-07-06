"""
Domain exception hierarchy.

All application exceptions derive from AppBaseException.
Never raise plain Python built-in exceptions from business logic —
always use domain exceptions so callers can handle them precisely.
"""
from __future__ import annotations

from http import HTTPStatus
from typing import Any, Optional


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------

class AppBaseException(Exception):
    """
    Root exception for all application errors.

    Attributes:
        message: Human-readable description.
        code: Machine-readable error code (e.g. "SESSION_NOT_FOUND").
        detail: Optional structured detail (dict or string).
        http_status: HTTP status code to return from the API layer.
    """

    message: str
    code: str
    detail: Optional[Any]
    http_status: int

    def __init__(
        self,
        message: str,
        code: str = "INTERNAL_ERROR",
        detail: Optional[Any] = None,
        http_status: int = HTTPStatus.INTERNAL_SERVER_ERROR,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.detail = detail
        self.http_status = http_status

    def __repr__(self) -> str:
        return f"{type(self).__name__}(code={self.code!r}, message={self.message!r})"


# ---------------------------------------------------------------------------
# Domain Exceptions
# ---------------------------------------------------------------------------

class DomainException(AppBaseException):
    """Base class for business logic violations."""

    def __init__(self, message: str, code: str = "DOMAIN_ERROR", **kwargs: Any) -> None:
        super().__init__(message, code=code, http_status=HTTPStatus.BAD_REQUEST, **kwargs)


class EntityNotFoundException(DomainException):
    """Raised when a requested entity does not exist."""

    def __init__(self, entity: str, entity_id: str) -> None:
        super().__init__(
            message=f"{entity} with ID '{entity_id}' was not found.",
            code=f"{entity.upper()}_NOT_FOUND",
            http_status=HTTPStatus.NOT_FOUND,
        )


class SessionNotFoundException(EntityNotFoundException):
    """Raised when an interview session does not exist."""

    def __init__(self, session_id: str) -> None:
        super().__init__("InterviewSession", session_id)


class UserNotFoundException(EntityNotFoundException):
    """Raised when a user does not exist."""

    def __init__(self, user_id: str) -> None:
        super().__init__("User", user_id)


class ResumeNotFoundException(EntityNotFoundException):
    """Raised when a resume does not exist."""

    def __init__(self, resume_id: str) -> None:
        super().__init__("Resume", resume_id)


class ReportNotFoundException(EntityNotFoundException):
    """Raised when a report does not exist."""

    def __init__(self, report_id: str) -> None:
        super().__init__("Report", report_id)


class InvalidSessionStateException(DomainException):
    """Raised when an operation is invalid for the current session state."""

    def __init__(self, session_id: str, current_state: str, expected_states: list[str]) -> None:
        super().__init__(
            message=(
                f"Session '{session_id}' is in state '{current_state}'. "
                f"Expected one of: {expected_states}."
            ),
            code="INVALID_SESSION_STATE",
            http_status=HTTPStatus.CONFLICT,
        )


class QuestionBudgetExhaustedException(DomainException):
    """Raised when the question budget for a session is exhausted."""

    def __init__(self, session_id: str, max_questions: int) -> None:
        super().__init__(
            message=f"Session '{session_id}' has reached its question limit ({max_questions}).",
            code="QUESTION_BUDGET_EXHAUSTED",
        )


class UnauthorizedSessionAccessException(DomainException):
    """Raised when a user tries to access another user's session."""

    def __init__(self) -> None:
        super().__init__(
            message="You do not have permission to access this session.",
            code="UNAUTHORIZED_SESSION_ACCESS",
            http_status=HTTPStatus.FORBIDDEN,
        )


class ResumeParseException(DomainException):
    """Raised when resume parsing fails."""

    def __init__(self, reason: str) -> None:
        super().__init__(
            message=f"Resume parsing failed: {reason}",
            code="RESUME_PARSE_FAILED",
        )


class DuplicateEntityException(DomainException):
    """Raised when an entity already exists (e.g., duplicate email)."""

    def __init__(self, entity: str, field: str, value: str) -> None:
        super().__init__(
            message=f"{entity} with {field}='{value}' already exists.",
            code=f"{entity.upper()}_ALREADY_EXISTS",
            http_status=HTTPStatus.CONFLICT,
        )


# ---------------------------------------------------------------------------
# Auth Exceptions
# ---------------------------------------------------------------------------

class AuthException(AppBaseException):
    """Base class for authentication and authorization errors."""

    def __init__(self, message: str, code: str = "AUTH_ERROR") -> None:
        super().__init__(message, code=code, http_status=HTTPStatus.UNAUTHORIZED)


class TokenExpiredException(AuthException):
    """Raised when a JWT or token has expired."""

    def __init__(self) -> None:
        super().__init__("Token has expired.", code="TOKEN_EXPIRED")


class InvalidTokenException(AuthException):
    """Raised when a token cannot be decoded or is malformed."""

    def __init__(self) -> None:
        super().__init__("Token is invalid.", code="TOKEN_INVALID")


class TokenRevokedException(AuthException):
    """Raised when a blacklisted token is used."""

    def __init__(self) -> None:
        super().__init__("Token has been revoked.", code="TOKEN_REVOKED")


class InsufficientPermissionsException(AppBaseException):
    """Raised when authenticated user lacks required permissions."""

    def __init__(self, required_permission: str = "") -> None:
        msg = "Insufficient permissions."
        if required_permission:
            msg = f"Permission '{required_permission}' is required."
        super().__init__(msg, code="INSUFFICIENT_PERMISSIONS", http_status=HTTPStatus.FORBIDDEN)


# ---------------------------------------------------------------------------
# Infrastructure Exceptions
# ---------------------------------------------------------------------------

class InfrastructureException(AppBaseException):
    """Base class for infrastructure-level errors (DB, cache, external APIs)."""

    def __init__(self, message: str, code: str = "INFRASTRUCTURE_ERROR") -> None:
        super().__init__(message, code=code, http_status=HTTPStatus.SERVICE_UNAVAILABLE)


class DatabaseException(InfrastructureException):
    """Raised on database connectivity or query errors."""

    def __init__(self, detail: str = "") -> None:
        msg = "A database error occurred."
        if detail:
            msg = f"Database error: {detail}"
        super().__init__(msg, code="DATABASE_ERROR")


class CacheException(InfrastructureException):
    """Raised on Redis cache errors."""

    def __init__(self, detail: str = "") -> None:
        super().__init__(f"Cache error: {detail}", code="CACHE_ERROR")


class StorageException(InfrastructureException):
    """Raised when object storage (S3/local) fails."""

    def __init__(self, detail: str = "") -> None:
        super().__init__(f"Storage error: {detail}", code="STORAGE_ERROR")


# ---------------------------------------------------------------------------
# LLM Provider Exceptions
# ---------------------------------------------------------------------------

class LLMProviderException(InfrastructureException):
    """Base class for LLM provider errors."""

    def __init__(self, message: str, code: str = "LLM_ERROR") -> None:
        super().__init__(message, code=code)


class LLMTimeoutException(LLMProviderException):
    """Raised when an LLM request times out."""

    def __init__(self, provider: str, timeout_s: float) -> None:
        super().__init__(
            f"LLM provider '{provider}' timed out after {timeout_s}s.",
            code="LLM_TIMEOUT",
        )


class LLMRateLimitException(LLMProviderException):
    """Raised when the LLM provider's rate limit is hit."""

    def __init__(self, provider: str) -> None:
        super().__init__(
            f"LLM provider '{provider}' rate limit exceeded.",
            code="LLM_RATE_LIMIT",
        )


class LLMQuotaExceededException(LLMProviderException):
    """Raised when the LLM provider quota is exhausted."""

    def __init__(self, provider: str) -> None:
        super().__init__(
            f"LLM provider '{provider}' quota exceeded.",
            code="LLM_QUOTA_EXCEEDED",
        )


class LLMInvalidResponseException(LLMProviderException):
    """Raised when the LLM returns a response that cannot be parsed."""

    def __init__(self, detail: str = "") -> None:
        super().__init__(
            f"LLM returned an invalid response. {detail}",
            code="LLM_INVALID_RESPONSE",
        )


class LLMCircuitBreakerOpenException(LLMProviderException):
    """Raised when the circuit breaker is open and blocking LLM calls."""

    def __init__(self, provider: str) -> None:
        super().__init__(
            f"LLM provider '{provider}' circuit breaker is OPEN. Falling back.",
            code="LLM_CIRCUIT_OPEN",
        )


# ---------------------------------------------------------------------------
# STT Exceptions
# ---------------------------------------------------------------------------

class STTException(InfrastructureException):
    """Raised on speech-to-text errors."""

    def __init__(self, detail: str = "") -> None:
        super().__init__(f"STT error: {detail}", code="STT_ERROR")


# ---------------------------------------------------------------------------
# TTS Exceptions
# ---------------------------------------------------------------------------

class TTSException(InfrastructureException):
    """Raised on text-to-speech errors."""

    def __init__(self, detail: str = "") -> None:
        super().__init__(f"TTS error: {detail}", code="TTS_ERROR")


# ---------------------------------------------------------------------------
# VAD Exceptions
# ---------------------------------------------------------------------------

class VADException(InfrastructureException):
    """Raised on voice activity detection errors."""

    def __init__(self, detail: str = "") -> None:
        super().__init__(f"VAD error: {detail}", code="VAD_ERROR")


# ---------------------------------------------------------------------------
# API / Validation Exceptions
# ---------------------------------------------------------------------------

class ValidationException(AppBaseException):
    """Raised when request input fails business-level validation."""

    def __init__(self, message: str, field: Optional[str] = None) -> None:
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            detail={"field": field} if field else None,
            http_status=HTTPStatus.UNPROCESSABLE_ENTITY,
        )


class RateLimitException(AppBaseException):
    """Raised when a client exceeds the rate limit."""

    def __init__(self, retry_after_s: int = 60) -> None:
        super().__init__(
            message="Rate limit exceeded. Please retry later.",
            code="RATE_LIMIT_EXCEEDED",
            detail={"retry_after_seconds": retry_after_s},
            http_status=HTTPStatus.TOO_MANY_REQUESTS,
        )


class ServiceUnavailableException(AppBaseException):
    """Raised when a downstream service is unavailable."""

    def __init__(self, service: str) -> None:
        super().__init__(
            message=f"Service '{service}' is temporarily unavailable.",
            code="SERVICE_UNAVAILABLE",
            http_status=HTTPStatus.SERVICE_UNAVAILABLE,
        )
