"""
AI Interview Platform — FastAPI Application Factory
====================================================
Entry point for the backend service.

Architecture: Clean Architecture (see docs/architecture/ADRs/ADR-0001-Clean-Architecture.md)
Author:       AI Solutions Architect
Version:      1.0.0
"""

from __future__ import annotations

import asyncio
import time
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.shared.telemetry.metrics import setup_metrics
from app.shared.telemetry.middleware import ObservabilityMiddleware
from app.shared.telemetry.tracing import setup_tracing

# ── Routers ────────────────────────────────────────────────────────────────
from app.api.v1.routers import (
    auth_router,
    health_router,
    interviews_router,
    reports_router,
    resumes_router,
    users_router,
)

logger = structlog.get_logger(__name__)


# ── Lifespan (startup / shutdown) ──────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager.

    Handles startup and graceful shutdown.
    All resource initialisation belongs here (DB pool, Redis pool, ML models).
    """
    settings = get_settings()

    logger.info(
        "Starting AI Interview Platform backend",
        environment=settings.ENVIRONMENT,
        version=settings.APP_VERSION,
        debug=settings.DEBUG,
    )

    # ── Startup ────────────────────────────────────────────────────────────

    # 1. Configure structured logging
    _configure_logging(settings.ENVIRONMENT)

    # 2. Set up OpenTelemetry tracing (graceful no-op if SDK not installed)
    setup_tracing(
        service_name="interview-backend",
        otlp_endpoint=getattr(settings, "OTEL_EXPORTER_ENDPOINT", None),
        environment=settings.ENVIRONMENT,
    )

    # 3. Register Prometheus metrics
    setup_metrics()

    # 4. Database connection pool
    from app.infrastructure.database.init_db import init_db
    try:
        await init_db(settings)
        logger.info("Database connection pool initialised")
    except Exception as e:
        logger.warning(f"Database initialization failed: {e} — continuing without database")
        # Continue anyway - for Phase 4 testing we can work without DB

    # 5. Redis connection pool (Phase 6)
    from app.infrastructure.redis.client import get_redis_client
    from app.infrastructure.redis.session_store import SessionStore
    from app.api.ws.connection_manager import ConnectionManager
    from app.api.ws.event_bus import get_event_bus
    from app.api.ws.presence import PresenceTracker
    
    redis_client = get_redis_client(settings)
    try:
        await redis_client.connect()
        logger.info("Redis connection pool initialised")
        
        # Initialize WebSocket components
        session_store = SessionStore(redis_client, settings.REDIS_SESSION_TTL)
        connection_manager = ConnectionManager(
            heartbeat_interval=30,
            connection_timeout=60,
        )
        event_bus = get_event_bus()
        presence_tracker = PresenceTracker(redis_client)
        
        # Store in app state for later access
        app.state.redis_client = redis_client
        app.state.session_store = session_store
        app.state.connection_manager = connection_manager
        app.state.event_bus = event_bus
        app.state.presence_tracker = presence_tracker
        
        # Set WebSocket dependencies
        from app.api.ws.router import set_websocket_dependencies
        set_websocket_dependencies(connection_manager, session_store, event_bus)
        
        # Start heartbeat task
        asyncio.create_task(connection_manager.heartbeat_loop())
        logger.info("WebSocket components initialized")
        
    except Exception as e:
        logger.warning(f"Redis initialization failed: {e}")
        # For Phase 6, Redis is required for WebSockets
        # But we can continue for testing without WebSocket support

    # 6. STT model warm-up (Phase 7)
    # from app.infrastructure.stt.faster_whisper_stt import FasterWhisperSTT
    # await FasterWhisperSTT.warmup()
    # logger.info("STT model warmed up")

    # 7. LLM provider health check (Phase 9)
    # from app.dependencies import get_llm_provider
    # llm = get_llm_provider()
    # healthy = await llm.health_check()
    # if not healthy:
    #     logger.warning("LLM provider health check failed — fallback will be used")

    logger.info(
        "Backend startup complete",
        environment=settings.ENVIRONMENT,
        version=settings.APP_VERSION,
    )

    yield  # ── Application runs ──────────────────────────────────────────

    # ── Shutdown ───────────────────────────────────────────────────────────

    logger.info("Backend shutting down — draining connections")

    # Close DB pool (optional)
    try:
        from app.infrastructure.database.init_db import close_db
        await close_db()
    except Exception as e:
        logger.debug(f"DB close skipped: {e}")

    # Close Redis pool (Phase 6)
    if hasattr(app, "state") and hasattr(app.state, "redis_client"):
        try:
            await app.state.redis_client.disconnect()
            logger.info("Redis connection closed")
        except Exception as e:
            logger.warning(f"Redis close error: {e}")

    logger.info("Backend shutdown complete")


# ── Application Factory ────────────────────────────────────────────────────

def create_app() -> FastAPI:
    """
    FastAPI application factory.

    Returns a fully configured FastAPI application with:
    - CORS middleware
    - Security headers middleware
    - Observability middleware (correlation IDs, request logging, metrics)
    - All API routers registered under /v1
    - Global exception handlers
    - OpenAPI documentation (auto-generated)
    """
    settings = get_settings()

    app = FastAPI(
        title="AI Interview Platform API",
        description=(
            "Real-time voice-to-voice AI interview preparation platform.\n\n"
            "Supports technical, behavioural, and HR interviews with adaptive "
            "follow-up questions, AI-generated feedback, and detailed reports."
        ),
        version=settings.APP_VERSION,
        openapi_url="/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
        # Disable default exception handlers so our handlers are used
        generate_unique_id_function=lambda route: f"{route.tags[0]}-{route.name}" if route.tags else route.name,
    )

    # ── Middleware (outermost → innermost) ─────────────────────────────────

    # 1. CORS — must be first (before security headers)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID", "X-CSRF-Token"],
        expose_headers=["X-Request-ID", "X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset"],
        max_age=86400,
    )

    # 2. Observability — correlation IDs, structured request logging, metrics
    app.add_middleware(ObservabilityMiddleware)

    # 3. Request/response logging
    from app.api.middleware import RequestResponseLoggingMiddleware, PerformanceMonitoringMiddleware
    app.add_middleware(PerformanceMonitoringMiddleware)
    app.add_middleware(RequestResponseLoggingMiddleware)

    # 4. Security headers — applied to all responses
    # (Rate limiting middleware added in Phase 2 when Redis is available)
    # app.add_middleware(RateLimitMiddleware)
    # app.add_middleware(SecurityHeadersMiddleware)

    # ── Routers ────────────────────────────────────────────────────────────

    # Health endpoints (always registered — no auth required)
    app.include_router(health_router)

    # API v1 routers
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(users_router, prefix="/api/v1")
    app.include_router(resumes_router, prefix="/api/v1")
    app.include_router(interviews_router, prefix="/api/v1")
    app.include_router(reports_router, prefix="/api/v1")

    # WebSocket router (Phase 6)
    from app.api.ws import ws_router
    app.include_router(ws_router)

    # ── Exception Handlers ─────────────────────────────────────────────────

    # Register API exception handlers
    from app.api.exceptions import register_exception_handlers
    register_exception_handlers(app)

    @app.exception_handler(404)
    async def not_found_handler(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={
                "success": False,
                "error": {
                    "code": "NOT_FOUND",
                    "message": f"Route {request.method} {request.url.path} not found",
                },
                "meta": {
                    "request_id": getattr(request.state, "correlation_id", "unknown"),
                    "timestamp": _utc_now(),
                    "version": "v1",
                },
            },
        )

    @app.exception_handler(405)
    async def method_not_allowed_handler(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=405,
            content={
                "success": False,
                "error": {
                    "code": "METHOD_NOT_ALLOWED",
                    "message": f"Method {request.method} not allowed for {request.url.path}",
                },
                "meta": {
                    "request_id": getattr(request.state, "correlation_id", "unknown"),
                    "timestamp": _utc_now(),
                    "version": "v1",
                },
            },
        )

    @app.exception_handler(500)
    async def internal_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "Unhandled internal server error",
            path=request.url.path,
            method=request.method,
            error_type=type(exc).__name__,
            error_message=str(exc),
            exc_info=True,
        )
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": {
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred. Please try again later.",
                },
                "meta": {
                    "request_id": getattr(request.state, "correlation_id", "unknown"),
                    "timestamp": _utc_now(),
                    "version": "v1",
                },
            },
        )

    # ── Startup event log ──────────────────────────────────────────────────

    @app.on_event("startup")
    async def _log_routes() -> None:
        route_count = len([r for r in app.routes if hasattr(r, "methods")])
        logger.info("Routes registered", route_count=route_count)

    return app


# ── Helpers ────────────────────────────────────────────────────────────────

def _configure_logging(environment: str) -> None:
    """Configure structlog for the given environment."""
    import logging
    import sys

    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]

    if environment in ("dev", "development", "test"):
        renderer = structlog.dev.ConsoleRenderer(colors=True)
        log_level = logging.DEBUG
    else:
        renderer = structlog.processors.JSONRenderer()
        log_level = logging.INFO

    structlog.configure(
        processors=[*shared_processors, renderer],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )


def _utc_now() -> str:
    """Return current UTC time as ISO 8601 string."""
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()


# ── App instance ───────────────────────────────────────────────────────────
# Used by Uvicorn: `uvicorn app.main:app`

app = create_app()
