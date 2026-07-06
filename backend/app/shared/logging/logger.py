"""
Structured logging configuration using structlog.

Provides:
- JSON logging for production
- Pretty console logging for development
- Correlation IDs and request IDs on every log record
- Performance logging helpers
- Sensitive data filtering
"""
from __future__ import annotations

import logging
import sys
import time
import uuid
from contextvars import ContextVar
from typing import Any

import structlog

# ---------------------------------------------------------------------------
# Context variables — propagated across async tasks automatically
# ---------------------------------------------------------------------------
_request_id: ContextVar[str] = ContextVar("request_id", default="")
_correlation_id: ContextVar[str] = ContextVar("correlation_id", default="")
_session_id: ContextVar[str] = ContextVar("session_id", default="")
_user_id: ContextVar[str] = ContextVar("user_id", default="")


def set_request_context(
    request_id: str | None = None,
    correlation_id: str | None = None,
    session_id: str | None = None,
    user_id: str | None = None,
) -> None:
    """Bind request-scoped context to the current async context."""
    if request_id:
        _request_id.set(request_id)
    if correlation_id:
        _correlation_id.set(correlation_id)
    if session_id:
        _session_id.set(session_id)
    if user_id:
        _user_id.set(user_id)


def get_request_id() -> str:
    """Return the current request ID or generate a new one."""
    return _request_id.get() or str(uuid.uuid4())


def get_correlation_id() -> str:
    """Return the current correlation ID."""
    return _correlation_id.get()


# ---------------------------------------------------------------------------
# Processors
# ---------------------------------------------------------------------------

SENSITIVE_KEYS = frozenset(
    {
        "password", "hashed_password", "token", "access_token",
        "refresh_token", "secret", "api_key", "private_key",
        "authorization", "cookie",
    }
)


def _filter_sensitive_data(
    logger: Any, method: str, event_dict: dict[str, Any]
) -> dict[str, Any]:
    """Remove or mask sensitive keys from log records."""
    for key in list(event_dict.keys()):
        if key.lower() in SENSITIVE_KEYS:
            event_dict[key] = "***REDACTED***"
    return event_dict


def _add_request_context(
    logger: Any, method: str, event_dict: dict[str, Any]
) -> dict[str, Any]:
    """Inject request context into every log record."""
    rid = _request_id.get()
    cid = _correlation_id.get()
    sid = _session_id.get()
    uid = _user_id.get()
    if rid:
        event_dict["request_id"] = rid
    if cid:
        event_dict["correlation_id"] = cid
    if sid:
        event_dict["session_id"] = sid
    if uid:
        event_dict["user_id"] = uid
    return event_dict


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

def configure_logging(log_level: str = "INFO", log_format: str = "json") -> None:
    """
    Configure structlog for the application.

    Call once at application startup (lifespan).

    Args:
        log_level: One of DEBUG, INFO, WARNING, ERROR, CRITICAL.
        log_format: "json" for production, "console" for development.
    """
    shared_processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        _add_request_context,
        _filter_sensitive_data,
    ]

    if log_format == "json":
        renderer: Any = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer(colors=True)

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
        foreign_pre_chain=shared_processors,
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    # Silence noisy libraries
    for noisy in ("uvicorn.access", "sqlalchemy.engine", "asyncio"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """
    Get a named structured logger.

    Usage:
        logger = get_logger(__name__)
        logger.info("session_started", session_id="abc", user_id="xyz")
    """
    return structlog.get_logger(name)


# ---------------------------------------------------------------------------
# Performance logging helper
# ---------------------------------------------------------------------------

class PerfTimer:
    """
    Context manager for measuring and logging operation duration.

    Usage:
        async with PerfTimer("llm_generate", logger, session_id=sid) as t:
            result = await llm.generate(...)
        # Logs: operation="llm_generate" duration_ms=342 session_id=...
    """

    def __init__(self, operation: str, log: Any, **context: Any) -> None:
        self.operation = operation
        self.log = log
        self.context = context
        self._start: float = 0.0
        self.duration_ms: float = 0.0

    def __enter__(self) -> "PerfTimer":
        self._start = time.perf_counter()
        return self

    def __exit__(self, *_: Any) -> None:
        self.duration_ms = (time.perf_counter() - self._start) * 1000
        self.log.debug(
            "performance",
            operation=self.operation,
            duration_ms=round(self.duration_ms, 2),
            **self.context,
        )

    async def __aenter__(self) -> "PerfTimer":
        return self.__enter__()

    async def __aexit__(self, *args: Any) -> None:
        self.__exit__(*args)
