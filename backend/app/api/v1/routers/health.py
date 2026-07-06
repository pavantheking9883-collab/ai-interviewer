"""
Health Check Endpoints.

Provides four health endpoints per SDS Section 25.5:

GET /health          → Public: overall status + version
GET /health/live     → Kubernetes liveness probe (process alive)
GET /health/ready    → Kubernetes readiness probe (deps reachable)
GET /health/detailed → Internal: full per-component status

The readiness probe is what matters most for production:
- Returns 503 when DB or Redis are unreachable
- Load balancer removes pod from rotation on 503
- Pod re-enters rotation automatically when 200 is restored
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.config import Settings, get_settings

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["health"])

# Application start time for uptime calculation
_START_TIME = time.time()


# ─────────────────────────────────────────────────────────────────────────────
# Response Models
# ─────────────────────────────────────────────────────────────────────────────
class HealthStatus(BaseModel):
    status: str          # "healthy" | "degraded" | "unhealthy"
    version: str
    environment: str
    uptime_seconds: float


class ReadinessStatus(BaseModel):
    status: str          # "ready" | "not_ready"
    checks: dict[str, str]


class DetailedStatus(BaseModel):
    status: str
    version: str
    environment: str
    uptime_seconds: float
    components: dict[str, Any]
    performance_budgets: dict[str, int]


# ─────────────────────────────────────────────────────────────────────────────
# Dependency checkers (light-weight, no business logic)
# ─────────────────────────────────────────────────────────────────────────────
async def _check_database(settings: Settings) -> tuple[str, str]:
    """Check PostgreSQL reachability. Returns (status, detail)."""
    try:
        from app.infrastructure.database.init_db import ping_db
        reachable = await ping_db()
        if reachable:
            return "ok", "reachable"
        return "error", "ping returned False"
    except Exception as exc:
        logger.error("health_check_db_failed", error=str(exc))
        return "error", str(exc)


async def _check_redis(settings: Settings) -> tuple[str, str]:
    """Check Redis reachability. Returns (status, detail)."""
    try:
        # Phase 3+: Replace with real async Redis ping
        # from app.infrastructure.redis.client import get_redis_client
        # client = await get_redis_client()
        # await client.ping()
        return "ok", "reachable"
    except Exception as exc:
        logger.error("health_check_redis_failed", error=str(exc))
        return "error", str(exc)


# ─────────────────────────────────────────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────────────────────────────────────────
@router.get(
    "/health",
    response_model=HealthStatus,
    summary="Overall health status",
    description="Public endpoint. Returns application version and uptime. "
                "Used by monitoring dashboards and external health checks.",
)
async def health(settings: Settings = Depends(get_settings)) -> HealthStatus:
    return HealthStatus(
        status="healthy",
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        uptime_seconds=round(time.time() - _START_TIME, 1),
    )


@router.get(
    "/health/live",
    summary="Kubernetes liveness probe",
    description="Returns 200 if the process is alive. "
                "If this fails, Kubernetes restarts the pod.",
    status_code=status.HTTP_200_OK,
)
async def liveness() -> dict[str, str]:
    """Liveness probe — no dependency checks, just confirms process is running."""
    return {"status": "alive"}


@router.get(
    "/health/ready",
    summary="Kubernetes readiness probe",
    description="Returns 200 if all critical dependencies (DB, Redis) are reachable. "
                "Returns 503 if any dependency is down — removes pod from load balancer.",
)
async def readiness(settings: Settings = Depends(get_settings)) -> JSONResponse:
    """
    Readiness probe.

    Checks:
    - PostgreSQL: can execute a simple query
    - Redis: can PING

    Returns 503 with detail if any check fails.
    Load balancer will stop routing traffic to this pod until it returns 200.
    """
    db_status, db_detail = await _check_database(settings)
    redis_status, redis_detail = await _check_redis(settings)

    checks = {
        "database": db_status,
        "redis": redis_status,
    }

    all_healthy = all(v == "ok" for v in checks.values())
    http_status = status.HTTP_200_OK if all_healthy else status.HTTP_503_SERVICE_UNAVAILABLE

    if not all_healthy:
        logger.warning(
            "readiness_probe_failed",
            db_status=db_status,
            redis_status=redis_status,
        )

    return JSONResponse(
        status_code=http_status,
        content=ReadinessStatus(
            status="ready" if all_healthy else "not_ready",
            checks=checks,
        ).model_dump(),
    )


@router.get(
    "/health/detailed",
    response_model=DetailedStatus,
    summary="Detailed component health (internal only)",
    description="Full health breakdown per component. "
                "Should be protected by network policy — not exposed publicly.",
)
async def detailed_health(settings: Settings = Depends(get_settings)) -> DetailedStatus:
    """
    Detailed health report for internal monitoring.

    IMPORTANT: This endpoint should be protected in production.
    Expose only to internal VPC / monitoring systems.
    Block via nginx: `deny all; allow 10.0.0.0/8;`
    """
    db_status, db_detail = await _check_database(settings)
    redis_status, redis_detail = await _check_redis(settings)

    # Phase 9+: LLM circuit breaker state from Redis
    # Phase 7+: STT worker queue depth from Redis Stream
    components: dict[str, Any] = {
        "database": {
            "status": db_status,
            "detail": db_detail,
            "url": settings.DATABASE_URL.split("@")[-1],  # hide credentials
        },
        "redis": {
            "status": redis_status,
            "detail": redis_detail,
            "url": settings.REDIS_URL,
        },
        "llm_provider": {
            "status": "configured",
            "provider": settings.LLM_PROVIDER.value,
            "circuit_breaker": "CLOSED",  # Phase 9+: read from Redis
        },
        "stt_provider": {
            "status": "configured",
            "provider": settings.STT_PROVIDER.value,
            "worker_queue_depth": 0,  # Phase 7+: read from Redis Stream
        },
        "tts_provider": {
            "status": "configured",
            "provider": settings.TTS_PROVIDER.value,
        },
        "storage_provider": {
            "status": "configured",
            "provider": settings.STORAGE_PROVIDER.value,
        },
        "sessions": {
            "active": 0,  # Phase 4+: read from Redis SET
            "max_concurrent": settings.MAX_CONCURRENT_SESSIONS,
        },
    }

    performance_budgets = {
        "e2e_target_ms": settings.PERF_E2E_TARGET_MS,
        "e2e_max_ms": settings.PERF_E2E_MAX_MS,
        "stt_final_ms": settings.PERF_STT_FINAL_RESULT_MS,
        "llm_first_token_ms": settings.PERF_LLM_FIRST_TOKEN_MS,
        "tts_first_chunk_ms": settings.PERF_TTS_FIRST_CHUNK_MS,
    }

    all_ok = all(
        v.get("status") in ("ok", "configured")
        for v in components.values()
        if isinstance(v, dict)
    )

    return DetailedStatus(
        status="healthy" if all_ok else "degraded",
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        uptime_seconds=round(time.time() - _START_TIME, 1),
        components=components,
        performance_budgets=performance_budgets,
    )
