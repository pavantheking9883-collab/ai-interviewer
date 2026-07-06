"""
API middleware for request/response logging and observability.

Middleware for:
- Request/response logging
- Correlation ID tracking
- Performance monitoring
"""

import time
import uuid
from typing import Callable

import structlog
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

logger = structlog.get_logger(__name__)


class RequestResponseLoggingMiddleware(BaseHTTPMiddleware):
    """
    Log all requests and responses with correlation IDs.

    Adds X-Request-ID header for tracking, logs request/response data,
    and measures request duration.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Log request and response."""
        # Generate or extract correlation ID
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id

        # Start timing
        start_time = time.time()

        # Log request
        logger.info(
            "API request received",
            method=request.method,
            path=request.url.path,
            query_string=request.url.query,
            request_id=request_id,
            client_host=request.client.host if request.client else "unknown",
        )

        try:
            # Call next middleware/handler
            response = await call_next(request)

            # Calculate duration
            duration_ms = (time.time() - start_time) * 1000

            # Log response
            logger.info(
                "API response sent",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_ms=f"{duration_ms:.2f}",
                request_id=request_id,
            )

            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id

            return response

        except Exception as e:
            # Calculate duration
            duration_ms = (time.time() - start_time) * 1000

            # Log error
            logger.error(
                "API request failed",
                method=request.method,
                path=request.url.path,
                duration_ms=f"{duration_ms:.2f}",
                request_id=request_id,
                error_type=type(e).__name__,
                error_message=str(e),
                exc_info=True,
            )

            raise


class PerformanceMonitoringMiddleware(BaseHTTPMiddleware):
    """
    Monitor and log slow requests.

    Logs warnings for requests exceeding performance budget thresholds.
    """

    # Performance budget thresholds (ms)
    THRESHOLDS = {
        "GET": 100,
        "POST": 200,
        "PUT": 200,
        "DELETE": 200,
        "PATCH": 200,
    }

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Monitor request performance."""
        start_time = time.time()
        response = await call_next(request)
        duration_ms = (time.time() - start_time) * 1000

        # Check threshold
        threshold = self.THRESHOLDS.get(request.method, 200)
        if duration_ms > threshold:
            logger.warning(
                "Slow API request detected",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_ms=f"{duration_ms:.2f}",
                threshold_ms=threshold,
            )

        return response
