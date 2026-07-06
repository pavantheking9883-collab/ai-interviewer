"""
Prometheus Metrics Registry.

Phase 0+1: Full metric definitions (stubs — no data collected yet).
Phase 4+:   Metrics populated as each service is implemented.
Phase 20:   Grafana dashboards wired to these metrics.

Usage:
    from app.shared.telemetry.metrics import METRICS

    # Record a latency observation
    METRICS.llm_first_token_ms.observe(423.5)

    # Increment a counter
    METRICS.llm_requests_total.labels(provider="gemini", status="success").inc()

    # Set a gauge
    METRICS.sessions_active.set(42)
"""
from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Conditional Prometheus import
# ─────────────────────────────────────────────────────────────────────────────
try:
    from prometheus_client import Counter, Gauge, Histogram, Summary, REGISTRY
    _PROMETHEUS_AVAILABLE = True
except ImportError:
    _PROMETHEUS_AVAILABLE = False
    logger.debug("prometheus_client not installed — metrics disabled")


# ─────────────────────────────────────────────────────────────────────────────
# No-op metric stubs — used when Prometheus is not installed
# ─────────────────────────────────────────────────────────────────────────────
class _NoOpMetric:
    def labels(self, **kwargs: Any) -> "_NoOpMetric": return self
    def observe(self, value: float) -> None: pass
    def inc(self, amount: float = 1) -> None: pass
    def dec(self, amount: float = 1) -> None: pass
    def set(self, value: float) -> None: pass


def _make_histogram(name: str, description: str, labels: list[str] | None = None, buckets: list[float] | None = None) -> Any:
    if not _PROMETHEUS_AVAILABLE:
        return _NoOpMetric()
    kwargs: dict[str, Any] = {"documentation": description}
    if labels:
        kwargs["labelnames"] = labels
    if buckets:
        kwargs["buckets"] = buckets
    try:
        return Histogram(name, **kwargs)
    except Exception:
        return _NoOpMetric()


def _make_counter(name: str, description: str, labels: list[str] | None = None) -> Any:
    if not _PROMETHEUS_AVAILABLE:
        return _NoOpMetric()
    kwargs: dict[str, Any] = {"documentation": description}
    if labels:
        kwargs["labelnames"] = labels
    try:
        return Counter(name, **kwargs)
    except Exception:
        return _NoOpMetric()


def _make_gauge(name: str, description: str, labels: list[str] | None = None) -> Any:
    if not _PROMETHEUS_AVAILABLE:
        return _NoOpMetric()
    kwargs: dict[str, Any] = {"documentation": description}
    if labels:
        kwargs["labelnames"] = labels
    try:
        return Gauge(name, **kwargs)
    except Exception:
        return _NoOpMetric()


# ─────────────────────────────────────────────────────────────────────────────
# Latency buckets tuned for voice pipeline (ms values)
# ─────────────────────────────────────────────────────────────────────────────
_FAST_BUCKETS_MS = [5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000]
_VOICE_BUCKETS_MS = [100, 200, 300, 500, 700, 1000, 1500, 2000, 3000, 5000, 10000]
_E2E_BUCKETS_MS = [500, 1000, 1500, 2000, 2500, 3000, 4000, 5000, 8000, 15000]


# ─────────────────────────────────────────────────────────────────────────────
# Metrics Registry
# ─────────────────────────────────────────────────────────────────────────────
class _MetricsRegistry:
    """
    Central registry for all application metrics.

    All metrics are defined here with consistent naming conventions:
    - Histograms:  <component>_<operation>_milliseconds
    - Counters:    <component>_<operation>_total
    - Gauges:      <component>_<state>
    """

    def __init__(self) -> None:
        # ── Voice Pipeline ──────────────────────────────────────────────────
        self.vad_latency_ms = _make_histogram(
            "vad_latency_milliseconds",
            "VAD processing latency per audio frame",
            buckets=_FAST_BUCKETS_MS,
        )
        self.stt_first_partial_ms = _make_histogram(
            "stt_first_partial_milliseconds",
            "Time from speech_start to first partial transcript",
            buckets=_VOICE_BUCKETS_MS,
        )
        self.stt_final_result_ms = _make_histogram(
            "stt_final_result_milliseconds",
            "Time from speech_end to final transcript",
            buckets=_VOICE_BUCKETS_MS,
        )
        self.audio_frames_total = _make_counter(
            "audio_frames_total",
            "Total audio frames received",
            labels=["status"],  # received | dropped | invalid
        )
        self.stt_word_error_rate = _make_gauge(
            "stt_word_error_rate",
            "Current word error rate (rolling 100-sample window)",
        )

        # ── LLM ─────────────────────────────────────────────────────────────
        self.llm_first_token_ms = _make_histogram(
            "llm_first_token_milliseconds",
            "Time from prompt sent to first token received",
            labels=["provider", "model"],
            buckets=_VOICE_BUCKETS_MS,
        )
        self.llm_response_ms = _make_histogram(
            "llm_response_milliseconds",
            "Total LLM response generation time",
            labels=["provider", "model", "use_case"],
            buckets=_VOICE_BUCKETS_MS,
        )
        self.llm_tokens_total = _make_counter(
            "llm_tokens_total",
            "Total LLM tokens consumed",
            labels=["provider", "token_type"],  # prompt | completion
        )
        self.llm_requests_total = _make_counter(
            "llm_requests_total",
            "Total LLM requests",
            labels=["provider", "use_case", "status"],  # success | error | fallback
        )
        self.llm_retries_total = _make_counter(
            "llm_retries_total",
            "Total LLM retry attempts",
            labels=["provider"],
        )
        self.llm_fallbacks_total = _make_counter(
            "llm_fallbacks_total",
            "Times question library fallback was triggered",
        )
        self.llm_circuit_breaker_open = _make_gauge(
            "llm_circuit_breaker_open",
            "LLM circuit breaker state (1=open, 0=closed)",
            labels=["provider"],
        )

        # ── TTS ─────────────────────────────────────────────────────────────
        self.tts_first_chunk_ms = _make_histogram(
            "tts_first_chunk_milliseconds",
            "Time from text input to first audio chunk",
            labels=["provider"],
            buckets=_VOICE_BUCKETS_MS,
        )
        self.tts_complete_ms = _make_histogram(
            "tts_complete_milliseconds",
            "Total TTS synthesis time",
            labels=["provider"],
            buckets=_VOICE_BUCKETS_MS,
        )
        self.tts_requests_total = _make_counter(
            "tts_requests_total",
            "Total TTS synthesis requests",
            labels=["provider", "status"],
        )

        # ── End-to-End ───────────────────────────────────────────────────────
        self.turn_total_ms = _make_histogram(
            "turn_total_milliseconds",
            "End-to-end turn latency: audio_end → first AI audio_chunk",
            buckets=_E2E_BUCKETS_MS,
        )
        self.prompt_build_ms = _make_histogram(
            "prompt_build_milliseconds",
            "Prompt construction time",
            buckets=_FAST_BUCKETS_MS,
        )
        self.context_enrichment_ms = _make_histogram(
            "context_enrichment_milliseconds",
            "Context enrichment assembly time",
            buckets=_FAST_BUCKETS_MS,
        )

        # ── Sessions ─────────────────────────────────────────────────────────
        self.sessions_active = _make_gauge(
            "sessions_active",
            "Number of currently active interview sessions",
        )
        self.sessions_started_total = _make_counter(
            "sessions_started_total",
            "Total interview sessions started",
            labels=["interview_type", "difficulty"],
        )
        self.sessions_completed_total = _make_counter(
            "sessions_completed_total",
            "Total interview sessions completed successfully",
            labels=["interview_type"],
        )
        self.sessions_abandoned_total = _make_counter(
            "sessions_abandoned_total",
            "Total interview sessions abandoned (disconnect + TTL)",
        )
        self.sessions_failed_total = _make_counter(
            "sessions_failed_total",
            "Total interview sessions failed with error",
            labels=["error_type"],
        )
        self.report_generation_ms = _make_histogram(
            "report_generation_milliseconds",
            "Time from session end to report persisted",
            buckets=[1000, 3000, 5000, 10000, 20000, 30000],
        )

        # ── WebSocket ─────────────────────────────────────────────────────────
        self.ws_connections_active = _make_gauge(
            "ws_connections_active",
            "Currently active WebSocket connections",
            labels=["connection_type"],  # event | audio
        )
        self.ws_events_total = _make_counter(
            "ws_events_total",
            "Total WebSocket events",
            labels=["direction", "event_type"],  # inbound | outbound
        )
        self.ws_connect_ms = _make_histogram(
            "ws_connect_milliseconds",
            "WebSocket connection establishment time",
            buckets=_FAST_BUCKETS_MS,
        )
        self.ws_reconnects_total = _make_counter(
            "ws_reconnects_total",
            "Total WebSocket reconnection attempts",
            labels=["outcome"],  # success | timeout
        )

        # ── Database ─────────────────────────────────────────────────────────
        self.db_query_ms = _make_histogram(
            "db_query_milliseconds",
            "Database query execution time",
            labels=["query_type", "table"],  # select | insert | update | delete
            buckets=_FAST_BUCKETS_MS,
        )
        self.db_pool_utilization = _make_gauge(
            "db_pool_utilization_percent",
            "Database connection pool utilization percentage",
        )
        self.db_errors_total = _make_counter(
            "db_errors_total",
            "Total database errors",
            labels=["error_type"],
        )

        # ── Cache (Redis) ────────────────────────────────────────────────────
        self.cache_operations_total = _make_counter(
            "cache_operations_total",
            "Total cache operations",
            labels=["operation", "status"],  # get/set/delete × hit/miss/error
        )
        self.cache_latency_ms = _make_histogram(
            "cache_latency_milliseconds",
            "Cache operation latency",
            labels=["operation"],
            buckets=_FAST_BUCKETS_MS,
        )

        # ── API ───────────────────────────────────────────────────────────────
        self.http_requests_total = _make_counter(
            "http_requests_total",
            "Total HTTP requests",
            labels=["method", "endpoint", "status_code"],
        )
        self.http_request_ms = _make_histogram(
            "http_request_milliseconds",
            "HTTP request processing time",
            labels=["method", "endpoint"],
            buckets=_FAST_BUCKETS_MS,
        )

        # ── STT Worker Queue ─────────────────────────────────────────────────
        self.stt_queue_depth = _make_gauge(
            "stt_queue_depth",
            "Number of audio segments waiting for transcription",
        )
        self.stt_worker_active = _make_gauge(
            "stt_worker_active",
            "Number of STT workers actively transcribing",
        )


# Singleton registry
METRICS = _MetricsRegistry()


def setup_metrics() -> None:
    """
    Initialize metrics during application startup.

    This is a no-op if Prometheus is not installed.
    Called during FastAPI lifespan startup.
    """
    if not _PROMETHEUS_AVAILABLE:
        logger.debug("Prometheus not available — metrics collection disabled")
        return

    logger.info("Metrics registry initialized")
    # Metrics are eagerly created in METRICS.__init__
    # This function is a placeholder for future initialization logic
    # (e.g., registering custom exporters, configuring scrapers, etc.)
