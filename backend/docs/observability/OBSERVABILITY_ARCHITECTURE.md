# Observability Architecture

**AI Interview Platform — Backend**  
**Version:** 1.0.0 | **Status:** Designed | **Implementation:** Phase 20

---

## Overview

The observability stack follows the three pillars:

```
┌──────────────────────────────────────────────────────────────┐
│                    OBSERVABILITY PILLARS                     │
│                                                              │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐ │
│  │    METRICS     │  │    TRACING     │  │    LOGGING     │ │
│  │                │  │                │  │                │ │
│  │ Prometheus     │  │ OpenTelemetry  │  │ structlog      │ │
│  │ Grafana        │  │ Grafana Tempo  │  │ Grafana Loki   │ │
│  │                │  │ / Jaeger       │  │                │ │
│  │ "What happened │  │ "Why did it    │  │ "What exactly  │ │
│  │  (quantified)" │  │  happen?"      │  │  happened?"    │ │
│  └────────────────┘  └────────────────┘  └────────────────┘ │
└──────────────────────────────────────────────────────────────┘
```

All three share a common **correlation ID** that links a log entry, a trace span, and a metric observation to the same user request.

---

## 1. Stack Components

| Component | Tool | Purpose | Phase |
|-----------|------|---------|-------|
| Metrics collection | Prometheus | Scrapes `/metrics` endpoint | Phase 20 |
| Metrics visualization | Grafana | Dashboards + alerts | Phase 20 |
| Distributed tracing | OpenTelemetry SDK | Instrument spans | Phase 4+ |
| Trace storage | Grafana Tempo | Store and query traces | Phase 20 |
| Log aggregation | Grafana Loki | Query structured logs | Phase 20 |
| Log shipping | Promtail | Tail container logs → Loki | Phase 20 |
| Error tracking | Sentry | Exception capture + alerts | Phase 20 |
| Alerting | Grafana Alerting | Rule-based alerts | Phase 20 |
| On-call | PagerDuty | Incident escalation | Phase 20 |

---

## 2. Data Flow

```
Application Services
        │
        ├─── Structured Logs (JSON) ──────► stdout/stderr
        │                                        │
        │                                        ▼
        │                                   Promtail
        │                                        │
        │                                        ▼
        │                                   Grafana Loki ──► Grafana
        │
        ├─── OTLP Spans ──────────────────► OpenTelemetry Collector
        │                                        │
        │                                        ▼
        │                                   Grafana Tempo ──► Grafana
        │
        ├─── /metrics endpoint ───────────► Prometheus
        │                                        │
        │                                        ▼
        │                                   Grafana ──► Alerts ──► PagerDuty
        │
        └─── Exceptions ──────────────────► Sentry
```

---

## 3. Trace Propagation

Every entry point creates a **root span** with a `trace_id`. That ID propagates through every downstream call in the voice pipeline.

```
HTTP POST /interviews/{id}/start
    │  trace_id = abc123
    │
    ├── DB: INSERT interview_session     [span: db.query]
    │       trace_id = abc123
    │
    └── EventBus: publish SessionStarted [span: event.publish]
            trace_id = abc123


WebSocket: audio_end event received
    │  trace_id = def456  (new trace per turn)
    │
    ├── STT Worker (separate process)    [span: stt.transcribe]
    │   │  trace_id = def456 (propagated via Redis metadata)
    │   └── GPU inference                [span: stt.inference]
    │
    ├── ContextEnricher.build()          [span: interview.context_enrich]
    │   │  trace_id = def456
    │   └── Redis reads (parallel)       [span: cache.get × 7]
    │
    ├── PromptBuilder.build()            [span: interview.prompt_build]
    │   trace_id = def456
    │
    ├── LLMProvider.stream_generate()   [span: llm.stream]
    │   │  trace_id = def456
    │   └── HTTP to Gemini API           [span: http.request]  ← auto-instrumented
    │
    └── TTSProvider.stream_synthesize() [span: tts.stream]
            trace_id = def456
```

A single turn generates ~15–20 spans. In Grafana Tempo, you can visualize the complete voice pipeline for any session with one trace ID.

---

## 4. Grafana Dashboards

### Dashboard 1: System Overview
```
Row 1: Key Metrics (gauges)
  - Active sessions
  - P95 E2E turn latency
  - LLM success rate
  - API error rate (5xx)

Row 2: Session Activity (time series)
  - Sessions started/completed per hour
  - Session abandonment rate

Row 3: Latency Distribution (heatmaps)
  - E2E turn latency heatmap
  - LLM first token latency heatmap
```

### Dashboard 2: Voice Pipeline
```
Row 1: VAD Metrics
  - VAD P95 latency
  - False positive/negative rate

Row 2: STT Metrics
  - STT first partial P50/P95
  - STT final P50/P95
  - STT queue depth (gauge)
  - Word error rate (gauge)

Row 3: TTS Metrics
  - TTS first chunk P50/P95
  - TTS synthesis errors
```

### Dashboard 3: LLM Performance
```
Row 1: Latency (time series)
  - First token P50/P95 per provider
  - Response completion P95

Row 2: Reliability (time series)
  - Success rate per provider
  - Retry rate
  - Fallback activation rate

Row 3: Cost (counters)
  - Tokens consumed (prompt / completion)
  - Estimated cost per hour

Row 4: Circuit Breaker
  - Circuit breaker state per provider (stat panel)
```

### Dashboard 4: Infrastructure
```
Row 1: Database
  - Query latency P95 by query type
  - Connection pool utilization
  - Error rate

Row 2: Redis
  - Operation latency P95
  - Cache hit/miss ratio
  - Memory usage

Row 3: Resource Utilization
  - CPU per service
  - Memory per service
  - Network I/O
```

---

## 5. Health Check Endpoints

| Endpoint | Purpose | Expected Response | Consumers |
|----------|---------|-------------------|-----------|
| `GET /health` | Overall status | `{"status": "healthy"}` | External monitors |
| `GET /health/live` | Process alive | `{"status": "alive"}` | k8s liveness probe |
| `GET /health/ready` | Deps reachable | `{"status": "ready"}` | k8s readiness probe |
| `GET /health/detailed` | Full breakdown | All component statuses | Internal only |
| `GET /metrics` | Prometheus scrape | Prometheus text format | Prometheus |

### Kubernetes Probe Configuration
```yaml
# k8s/api-deployment.yaml
livenessProbe:
  httpGet:
    path: /health/live
    port: 8000
  initialDelaySeconds: 10
  periodSeconds: 10
  failureThreshold: 3

readinessProbe:
  httpGet:
    path: /health/ready
    port: 8000
  initialDelaySeconds: 15
  periodSeconds: 5
  failureThreshold: 2

startupProbe:
  httpGet:
    path: /health/ready
    port: 8000
  initialDelaySeconds: 0
  periodSeconds: 5
  failureThreshold: 12   # 60s startup window
```

---

## 6. Alert Rules Summary

| Alert | Condition | Severity | Action |
|-------|-----------|----------|--------|
| E2ELatencyHigh | P95 turn > 4000ms for 2m | Critical | PagerDuty |
| LLMCircuitOpen | Circuit breaker OPEN for 1m | Critical | PagerDuty |
| LLMSuccessLow | Success rate < 97% for 1m | Critical | PagerDuty |
| STTQueueDeep | Queue depth > 50 for 5m | Warning | Slack + auto-scale |
| SessionCapacity | Active sessions > 450 for 2m | Warning | Slack + auto-scale |
| AudioDropRateHigh | Drop rate > 1% for 1m | Warning | Slack |
| DBPoolHigh | Pool utilization > 90% | Warning | Slack |
| PodRestarting | Pod restart count > 3/hour | Warning | Slack |

---

## 7. Log Correlation

Every log entry MUST include these fields for cross-system correlation:

```json
{
  "timestamp": "2026-07-05T10:30:00.123Z",
  "level": "info",
  "event": "turn_completed",
  "service": "ai-interview-api",
  "environment": "production",
  "correlation_id": "abc123",
  "request_id": "req-456",
  "trace_id": "def789abc123",
  "span_id": "01234567",
  "session_id": "uuid",
  "user_id": "uuid",
  "turn_no": 3,
  "duration_ms": 2340
}
```

To find all logs for a trace: `{trace_id="def789abc123"}` in Loki.
To find the trace: use `def789abc123` in Grafana Tempo.
To find metrics spike: correlate with Prometheus at same timestamp.

---

## 8. Sentry Integration

```python
# app/main.py (Phase 20)
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

sentry_sdk.init(
    dsn=settings.SENTRY_DSN,
    integrations=[FastApiIntegration(), SqlalchemyIntegration()],
    environment=settings.ENVIRONMENT.value,
    traces_sample_rate=0.1,  # 10% of requests traced in Sentry
    # IMPORTANT: Scrub PII from error reports
    before_send=scrub_pii_from_event,
)
```

PII scrubbing rules:
- Remove `email`, `password`, `hashed_password` from event data
- Replace transcript text with `[REDACTED]` in error payloads
- Remove JWT tokens from request headers in error context

---

## 9. Current State (Phase 0+1)

| Component | Status | Notes |
|-----------|--------|-------|
| Metrics registry | ✅ Defined | `app/shared/telemetry/metrics.py` |
| Tracing setup | ✅ Defined | `app/shared/telemetry/tracing.py` |
| Middleware | ✅ Defined | `app/shared/telemetry/middleware.py` |
| Health endpoints | ✅ Implemented | All 4 endpoints live |
| Prometheus scraping | ⏸ Phase 20 | Config in `infra/prometheus/` |
| Grafana dashboards | ⏸ Phase 20 | JSON in `infra/grafana/` |
| Loki + Promtail | ⏸ Phase 20 | Docker Compose in `infra/` |
| Grafana Tempo | ⏸ Phase 20 | OTLP endpoint config |
| Sentry SDK | ⏸ Phase 20 | `SENTRY_DSN` already in config |

---

*Observability is not optional. Every engineer is responsible for instrumenting the code they write.*
