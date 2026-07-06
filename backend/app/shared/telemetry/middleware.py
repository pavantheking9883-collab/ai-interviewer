"""
Observability Middleware.

Injects:
1. Correlation ID (X-Correlation-ID header or generated UUID)
2. Request ID (per-request UUID)
3. Trace ID from OpenTelemetry (for log correlation)
4. Request/response logging with latency
5. HTTP metrics recording

Applied in app/main.py via app.add_middleware(ObservabilityMiddleware)
"""
from __future__ import annotations

import time
import uuid
from typing import Callable

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from app.shared.telemetry.metrics import METRICS
from app.shared.telemetry.tracing import get_current_trace_id

logger = structlog.get_logger(__name__)

# Headers used for distributed tracing correlation
CORRELATION_ID_HEADER = "X-Correlation-ID"
REQUEST_ID_HEADER = "X-Request-ID"
TRACE_ID_HEADER = "X-Trace-ID"

# Paths excluded from logging (high-frequency health checks)
_SILENT_PATHS = {"/health", "/health/live", "/health/ready", "/metrics"}


class ObservabilityMiddleware(BaseHTTPMiddleware):
    """
    Middleware that adds correlation IDs, request logging, and metrics to every request.

    Correlation ID: Created by gateway or client; propagated through all services.
    Request ID:     Created fresh per request; unique within this service.
    Trace ID:       From OpenTelemetry span context (empty if tracing disabled).
    """

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # ── Generate / propagate IDs ────────────────────────────────────────
        correlation_id = (
            request.headers.get(CORRELATION_ID_HEADER)
            or str(uuid.uuid4())
        )
        request_id = str(uuid.uuid4())

        # Bind IDs to structlog context for all log entries in this request
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            correlation_id=correlation_id,
            request_id=request_id,
        )

        # Store on request state for access in route handlers
        request.state.correlation_id = correlation_id
        request.state.request_id = request_id

        # ── Time the request ────────────────────────────────────────────────
        start_time = time.perf_counter()
        status_code = 500
        response = None

        try:
            response = await call_next(request)
            status_code = response.status_code
        except Exception as exc:
            logger.error(
                "unhandled_request_error",
                method=request.method,
                path=request.url.path,
                error=str(exc),
                exc_info=True,
            )
            raise
        finally:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            trace_id = get_current_trace_id()

            # Add IDs to response headers (if response exists)
            if response is not None:
                response.headers[CORRELATION_ID_HEADER] = correlation_id
                response.headers[REQUEST_ID_HEADER] = request_id
                if trace_id:
                    response.headers[TRACE_ID_HEADER] = trace_id

            # Log request (skip health checks to reduce noise)
            if request.url.path not in _SILENT_PATHS:
                log_level = "warning" if status_code >= 400 else "info"
                getattr(logger, log_level)(
                    "http_request",
                    method=request.method,
                    path=request.url.path,
                    status_code=status_code,
                    duration_ms=round(elapsed_ms, 2),
                    trace_id=trace_id or None,
                )

            # Record Prometheus metric
            METRICS.http_requests_total.labels(
                method=request.method,
                endpoint=request.url.path,
                status_code=str(status_code),
            ).inc()
            METRICS.http_request_ms.labels(
                method=request.method,
                endpoint=request.url.path,
            ).observe(elapsed_ms)

        return response


def get_correlation_id(request: Request) -> str:
    """Extract correlation ID from request state (set by middleware)."""
    return getattr(request.state, "correlation_id", str(uuid.uuid4()))


def get_request_id(request: Request) -> str:
    """Extract request ID from request state (set by middleware)."""
    return getattr(request.state, "request_id", str(uuid.uuid4()))
