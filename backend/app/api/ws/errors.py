"""
WebSocket error handling and recovery.

Handles:
- Redis unavailable
- Connection lost
- Unexpected disconnect
- Duplicate connections
- Invalid message
- Timeout
"""

from enum import Enum

import structlog

logger = structlog.get_logger(__name__)


class ErrorCode(str, Enum):
    """WebSocket error codes."""

    # Connection errors
    REDIS_UNAVAILABLE = "REDIS_UNAVAILABLE"
    CONNECTION_LOST = "CONNECTION_LOST"
    UNEXPECTED_DISCONNECT = "UNEXPECTED_DISCONNECT"
    DUPLICATE_CONNECTION = "DUPLICATE_CONNECTION"

    # Message errors
    INVALID_MESSAGE = "INVALID_MESSAGE"
    MESSAGE_TIMEOUT = "MESSAGE_TIMEOUT"
    MESSAGE_TOO_LARGE = "MESSAGE_TOO_LARGE"

    # Session errors
    SESSION_NOT_FOUND = "SESSION_NOT_FOUND"
    SESSION_EXPIRED = "SESSION_EXPIRED"
    SESSION_INVALID_STATE = "SESSION_INVALID_STATE"

    # Auth errors
    AUTHENTICATION_FAILED = "AUTHENTICATION_FAILED"
    TOKEN_EXPIRED = "TOKEN_EXPIRED"
    UNAUTHORIZED = "UNAUTHORIZED"

    # Server errors
    INTERNAL_ERROR = "INTERNAL_ERROR"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"


class ErrorSeverity(str, Enum):
    """Error severity levels."""

    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class WebSocketError:
    """WebSocket error with recovery strategy."""

    def __init__(
        self,
        code: ErrorCode,
        message: str,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        recoverable: bool = False,
        retry_after_ms: int = 0,
    ):
        self.code = code
        self.message = message
        self.severity = severity
        self.recoverable = recoverable
        self.retry_after_ms = retry_after_ms

    def to_dict(self) -> dict:
        """Convert to dict for transmission."""
        return {
            "code": self.code.value,
            "message": self.message,
            "severity": self.severity.value,
            "recoverable": self.recoverable,
            "retry_after_ms": self.retry_after_ms if self.recoverable else None,
        }

    def __str__(self) -> str:
        return f"{self.code.value}: {self.message}"


# =============================================================================
# Error Factory
# =============================================================================


def redis_unavailable() -> WebSocketError:
    """Redis connection unavailable."""
    return WebSocketError(
        code=ErrorCode.REDIS_UNAVAILABLE,
        message="Redis connection unavailable",
        severity=ErrorSeverity.CRITICAL,
        recoverable=True,
        retry_after_ms=5000,
    )


def connection_lost() -> WebSocketError:
    """Connection to server lost."""
    return WebSocketError(
        code=ErrorCode.CONNECTION_LOST,
        message="Connection to server lost",
        severity=ErrorSeverity.ERROR,
        recoverable=True,
        retry_after_ms=2000,
    )


def unexpected_disconnect() -> WebSocketError:
    """Unexpected disconnect from server."""
    return WebSocketError(
        code=ErrorCode.UNEXPECTED_DISCONNECT,
        message="Unexpected disconnect from server",
        severity=ErrorSeverity.WARNING,
        recoverable=True,
        retry_after_ms=3000,
    )


def duplicate_connection(session_id: str) -> WebSocketError:
    """Duplicate connection for session."""
    return WebSocketError(
        code=ErrorCode.DUPLICATE_CONNECTION,
        message=f"Duplicate connection for session {session_id}",
        severity=ErrorSeverity.WARNING,
        recoverable=False,
    )


def invalid_message(reason: str = "") -> WebSocketError:
    """Invalid message received."""
    msg = "Invalid message"
    if reason:
        msg = f"{msg}: {reason}"

    return WebSocketError(
        code=ErrorCode.INVALID_MESSAGE,
        message=msg,
        severity=ErrorSeverity.WARNING,
        recoverable=False,
    )


def message_timeout() -> WebSocketError:
    """Message processing timeout."""
    return WebSocketError(
        code=ErrorCode.MESSAGE_TIMEOUT,
        message="Message processing timeout",
        severity=ErrorSeverity.ERROR,
        recoverable=True,
        retry_after_ms=5000,
    )


def message_too_large() -> WebSocketError:
    """Message too large."""
    return WebSocketError(
        code=ErrorCode.MESSAGE_TOO_LARGE,
        message="Message exceeds maximum size",
        severity=ErrorSeverity.WARNING,
        recoverable=False,
    )


def session_not_found(session_id: str) -> WebSocketError:
    """Session not found."""
    return WebSocketError(
        code=ErrorCode.SESSION_NOT_FOUND,
        message=f"Session {session_id} not found",
        severity=ErrorSeverity.ERROR,
        recoverable=False,
    )


def session_expired(session_id: str) -> WebSocketError:
    """Session expired."""
    return WebSocketError(
        code=ErrorCode.SESSION_EXPIRED,
        message=f"Session {session_id} has expired",
        severity=ErrorSeverity.ERROR,
        recoverable=False,
    )


def session_invalid_state(session_id: str, current_state: str, expected: str) -> WebSocketError:
    """Session in invalid state."""
    return WebSocketError(
        code=ErrorCode.SESSION_INVALID_STATE,
        message=f"Session in invalid state: {current_state} (expected: {expected})",
        severity=ErrorSeverity.ERROR,
        recoverable=True,
        retry_after_ms=1000,
    )


def authentication_failed() -> WebSocketError:
    """Authentication failed."""
    return WebSocketError(
        code=ErrorCode.AUTHENTICATION_FAILED,
        message="Authentication failed",
        severity=ErrorSeverity.ERROR,
        recoverable=False,
    )


def token_expired() -> WebSocketError:
    """Token expired."""
    return WebSocketError(
        code=ErrorCode.TOKEN_EXPIRED,
        message="Authentication token has expired",
        severity=ErrorSeverity.ERROR,
        recoverable=True,
        retry_after_ms=0,  # Client should refresh immediately
    )


def unauthorized() -> WebSocketError:
    """Unauthorized access."""
    return WebSocketError(
        code=ErrorCode.UNAUTHORIZED,
        message="Unauthorized to access this session",
        severity=ErrorSeverity.ERROR,
        recoverable=False,
    )


def internal_error(detail: str = "") -> WebSocketError:
    """Internal server error."""
    msg = "Internal server error"
    if detail:
        msg = f"{msg}: {detail}"

    return WebSocketError(
        code=ErrorCode.INTERNAL_ERROR,
        message=msg,
        severity=ErrorSeverity.ERROR,
        recoverable=True,
        retry_after_ms=5000,
    )


def service_unavailable() -> WebSocketError:
    """Service unavailable."""
    return WebSocketError(
        code=ErrorCode.SERVICE_UNAVAILABLE,
        message="Service temporarily unavailable",
        severity=ErrorSeverity.CRITICAL,
        recoverable=True,
        retry_after_ms=10000,
    )


# =============================================================================
# Error Recovery Strategies
# =============================================================================


class RecoveryStrategy:
    """Strategy for recovering from errors."""

    def __init__(self, error: WebSocketError):
        self.error = error

    def should_retry(self) -> bool:
        """Should client retry?"""
        return self.error.recoverable

    def get_retry_delay_ms(self) -> int:
        """Get delay before retry in milliseconds."""
        return self.error.retry_after_ms

    def should_reconnect(self) -> bool:
        """Should client attempt reconnection?"""
        # Recoverable errors suggest reconnection
        return self.error.recoverable

    def should_notify_user(self) -> bool:
        """Should user be notified of error?"""
        # Notify on WARNING or higher severity
        return self.error.severity in [
            ErrorSeverity.WARNING,
            ErrorSeverity.ERROR,
            ErrorSeverity.CRITICAL,
        ]

    def get_user_message(self) -> str:
        """Get user-friendly message."""
        if self.error.severity == ErrorSeverity.CRITICAL:
            return "Connection error. Please refresh and try again."

        if self.error.code == ErrorCode.REDIS_UNAVAILABLE:
            return "Service temporarily unavailable. Retrying..."

        if self.error.recoverable:
            return f"Connection issue. Reconnecting in {self.error.retry_after_ms}ms..."

        return self.error.message
