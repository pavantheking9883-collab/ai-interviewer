"""
OpenTelemetry Distributed Tracing Setup.

Phase 0+1: Stub with full interface. Activates when OTEL_EXPORTER_OTLP_ENDPOINT is set.
Phase 20:  Full instrumentation across all services.

Trace propagation flow:
    HTTP Request → FastAPI Middleware → Core Services → LLM/STT/TTS Adapters
    All spans share the same trace_id, enabling end-to-end reconstruction.

Usage:
    from app.shared.telemetry.tracing import get_tracer, traced

    tracer = get_tracer(__name__)

    # As context manager
    with tracer.start_as_current_span("llm.generate") as span:
        span.set_attribute("llm.provider", "gemini")
        span.set_attribute("llm.model", "gemini-2.0-flash")
        result = await llm.generate(prompt)

    # As decorator
    @traced("stt.transcribe", attributes={"stt.model": "medium"})
    async def transcribe(audio: bytes) -> str:
        ...
"""
from __future__ import annotations

import functools
import logging
from contextlib import contextmanager
from typing import Any, Callable, Generator

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Conditional OpenTelemetry import — graceful degradation if not installed
# ─────────────────────────────────────────────────────────────────────────────
try:
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
    from opentelemetry.instrumentation.redis import RedisInstrumentor
    from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
    from opentelemetry.sdk.resources import SERVICE_NAME, Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    _OTEL_AVAILABLE = True
except ImportError:
    _OTEL_AVAILABLE = False
    logger.debug("OpenTelemetry not installed — tracing disabled (install opentelemetry-sdk)")

# ─────────────────────────────────────────────────────────────────────────────
# No-op tracer for when OTEL is not configured
# ─────────────────────────────────────────────────────────────────────────────
class _NoOpSpan:
    """No-op span used when tracing is disabled."""
    def set_attribute(self, key: str, value: Any) -> None: pass
    def set_status(self, *args: Any, **kwargs: Any) -> None: pass
    def record_exception(self, exception: Exception) -> None: pass
    def add_event(self, name: str, attributes: dict | None = None) -> None: pass
    def __enter__(self) -> "_NoOpSpan": return self
    def __exit__(self, *args: Any) -> None: pass


class _NoOpTracer:
    """No-op tracer used when OTEL endpoint is not configured."""
    def start_as_current_span(self, name: str, **kwargs: Any) -> _NoOpSpan:
        return _NoOpSpan()

    def start_span(self, name: str, **kwargs: Any) -> _NoOpSpan:
        return _NoOpSpan()


_tracer_instance: _NoOpTracer | Any = _NoOpTracer()
_initialized = False


# ─────────────────────────────────────────────────────────────────────────────
# Initialization
# ─────────────────────────────────────────────────────────────────────────────
def setup_tracing(
    service_name: str,
    otlp_endpoint: str | None,
    environment: str = "development",
) -> None:
    """
    Initialize OpenTelemetry tracing.

    Called once at application startup (app/main.py lifespan).
    No-ops gracefully if otlp_endpoint is None or OTEL not installed.

    Args:
        service_name:   Service identifier (e.g. "ai-interview-api")
        otlp_endpoint:  OTLP gRPC endpoint (e.g. "http://localhost:4317")
                        None → tracing disabled
        environment:    Deployment environment for resource labeling
    """
    global _tracer_instance, _initialized

    if _initialized:
        return

    if not otlp_endpoint:
        logger.info("OTEL_EXPORTER_OTLP_ENDPOINT not set — tracing disabled")
        _initialized = True
        return

    if not _OTEL_AVAILABLE:
        logger.warning(
            "OpenTelemetry packages not installed — tracing disabled. "
            "Run: pip install opentelemetry-sdk opentelemetry-exporter-otlp"
        )
        _initialized = True
        return

    try:
        resource = Resource.create({
            SERVICE_NAME: service_name,
            "deployment.environment": environment,
            "service.version": "0.1.0",
        })

        provider = TracerProvider(resource=resource)
        exporter = OTLPSpanExporter(endpoint=otlp_endpoint)
        provider.add_span_processor(BatchSpanProcessor(exporter))
        trace.set_tracer_provider(provider)

        _tracer_instance = trace.get_tracer(service_name)

        # Auto-instrument common libraries
        FastAPIInstrumentor().instrument()
        HTTPXClientInstrumentor().instrument()
        RedisInstrumentor().instrument()
        SQLAlchemyInstrumentor().instrument()

        logger.info(
            "OpenTelemetry tracing initialized",
            extra={"service": service_name, "endpoint": otlp_endpoint},
        )
        _initialized = True

    except Exception as exc:
        logger.error(f"Failed to initialize tracing: {exc} — continuing without tracing")
        _initialized = True


def get_tracer(name: str) -> Any:
    """
    Return the tracer for a given module.

    Usage:
        tracer = get_tracer(__name__)
        with tracer.start_as_current_span("operation.name") as span:
            span.set_attribute("key", "value")
    """
    if _OTEL_AVAILABLE and _initialized and not isinstance(_tracer_instance, _NoOpTracer):
        return trace.get_tracer(name)
    return _NoOpTracer()


def traced(
    span_name: str,
    attributes: dict[str, Any] | None = None,
) -> Callable:
    """
    Decorator that wraps an async function in a trace span.

    Usage:
        @traced("llm.generate", attributes={"llm.provider": "gemini"})
        async def generate_question(prompt: str) -> str:
            ...
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            tracer = get_tracer(func.__module__)
            with tracer.start_as_current_span(span_name) as span:
                if attributes:
                    for key, value in attributes.items():
                        span.set_attribute(key, value)
                try:
                    return await func(*args, **kwargs)
                except Exception as exc:
                    span.record_exception(exc)
                    raise
        return wrapper
    return decorator


def get_current_trace_id() -> str:
    """
    Return the current trace ID as a hex string for logging correlation.

    Returns empty string if tracing is disabled.
    """
    if not _OTEL_AVAILABLE:
        return ""
    try:
        ctx = trace.get_current_span().get_span_context()
        if ctx.is_valid:
            return format(ctx.trace_id, "032x")
    except Exception:
        pass
    return ""


def get_current_span_id() -> str:
    """Return the current span ID as a hex string."""
    if not _OTEL_AVAILABLE:
        return ""
    try:
        ctx = trace.get_current_span().get_span_context()
        if ctx.is_valid:
            return format(ctx.span_id, "016x")
    except Exception:
        pass
    return ""


# ─────────────────────────────────────────────────────────────────────────────
# Span name constants — use these to avoid magic strings
# ─────────────────────────────────────────────────────────────────────────────
class SpanNames:
    """Canonical span names for consistent trace visualization."""

    # Voice pipeline
    VAD_PROCESS_FRAME = "vad.process_frame"
    STT_TRANSCRIBE = "stt.transcribe"
    STT_STREAM = "stt.stream_transcribe"
    TTS_SYNTHESIZE = "tts.synthesize"
    TTS_STREAM = "tts.stream_synthesize"

    # LLM
    LLM_GENERATE = "llm.generate"
    LLM_STREAM = "llm.stream_generate"
    LLM_STRUCTURED = "llm.structured_generate"
    LLM_EMBED = "llm.embed"

    # Interview pipeline
    PROMPT_BUILD = "interview.prompt_build"
    CONTEXT_ENRICH = "interview.context_enrich"
    DECISION_ENGINE = "interview.decision"
    ORCHESTRATOR_TURN = "interview.turn"
    EVALUATION_ENGINE = "interview.evaluate"
    EMOTION_ENGINE = "interview.emotion"

    # Infrastructure
    DB_QUERY = "db.query"
    CACHE_GET = "cache.get"
    CACHE_SET = "cache.set"
    EVENT_PUBLISH = "event.publish"

    # API
    WS_CONNECT = "ws.connect"
    WS_EVENT = "ws.event"
    HTTP_REQUEST = "http.request"


# ─────────────────────────────────────────────────────────────────────────────
# Attribute key constants — use these to ensure consistent attribute names
# ─────────────────────────────────────────────────────────────────────────────
class SpanAttributes:
    """Canonical span attribute keys for consistent querying in Grafana Tempo."""

    # Session context
    SESSION_ID = "interview.session_id"
    USER_ID = "interview.user_id"
    TURN_NO = "interview.turn_no"
    INTERVIEW_TYPE = "interview.type"

    # LLM attributes
    LLM_PROVIDER = "llm.provider"
    LLM_MODEL = "llm.model"
    LLM_PROMPT_TOKENS = "llm.prompt_tokens"
    LLM_COMPLETION_TOKENS = "llm.completion_tokens"
    LLM_TEMPERATURE = "llm.temperature"
    LLM_LATENCY_MS = "llm.latency_ms"
    LLM_FIRST_TOKEN_MS = "llm.first_token_ms"

    # STT attributes
    STT_MODEL = "stt.model"
    STT_DURATION_MS = "stt.audio_duration_ms"
    STT_CONFIDENCE = "stt.confidence"
    STT_LANGUAGE = "stt.language"

    # TTS attributes
    TTS_PROVIDER = "tts.provider"
    TTS_VOICE = "tts.voice"
    TTS_CHAR_COUNT = "tts.char_count"

    # Performance
    LATENCY_MS = "perf.latency_ms"
    BUDGET_MS = "perf.budget_ms"
    WITHIN_BUDGET = "perf.within_budget"
