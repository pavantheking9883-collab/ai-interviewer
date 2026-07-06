# Logging Standards

**AI Interview Platform — Backend**  
**Version:** 1.0.0 | **Status:** Designed | **Enhanced:** Phase 0+1 Hardening

---

## Log Levels

| Level | Use Case | Example |
|-------|----------|---------|
| `DEBUG` | Detailed diagnostic info | Variable values, function entry/exit, trace-level debugging |
| `INFO` | General informational messages | Request received, session started, business events |
| `WARNING` | Potentially harmful situations | Retry attempt, deprecated feature used, approaching limits |
| `ERROR` | Error events that allow app to continue | Failed LLM call (with fallback), validation error, recoverable failures |
| `CRITICAL` | Severe errors requiring immediate attention | Database unreachable, all LLM providers down, data corruption |

---

## Log Format

### Structured JSON Logs

All logs MUST be JSON-formatted for parsing by log aggregation tools (ELK, Grafana Loki, CloudWatch).

**Standard Fields:**

```json
{
  "timestamp": "2026-07-05T14:30:00.123456Z",
  "level": "INFO",
  "logger": "app.domain.interview.orchestrator",
  "message": "Turn executed successfully",
  "correlation_id": "req-abc123-def456",
  "session_id": "session-uuid-here",
  "user_id": "user-uuid-here",
  "trace_id": "0af7651916cd43dd8448eb211c80319c",
  "span_id": "b7ad6b7169203331",
  "module": "orchestrator",
  "function": "execute_turn",
  "file": "orchestrator.py",
  "line": 142,
  "environment": "production",
  "service": "interview-backend",
  "version": "1.2.0",
  "context": {
    "turn_id": "turn-uuid",
    "turn_type": "question",
    "duration_ms": 234,
    "llm_provider": "gemini",
    "evaluation_score": 7.5
  }
}
```

### Required Fields

| Field | Type | Description |
|-------|------|-------------|
| `timestamp` | ISO 8601 | UTC timestamp with microseconds |
| `level` | string | Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL) |
| `logger` | string | Hierarchical logger name (module path) |
| `message` | string | Human-readable log message |
| `correlation_id` | string | Request/operation correlation ID |
| `environment` | string | Environment (dev, staging, prod) |
| `service` | string | Service name (for distributed tracing) |
| `version` | string | Application version |

### Optional Context Fields

| Field | Type | Description |
|-------|------|-------------|
| `session_id` | string | Interview session ID |
| `user_id` | string | User ID (omit for anonymous) |
| `trace_id` | string | OpenTelemetry trace ID |
| `span_id` | string | OpenTelemetry span ID |
| `module` | string | Python module name |
| `function` | string | Function name |
| `file` | string | Source file name |
| `line` | integer | Line number |
| `context` | object | Domain-specific context |

---

## Contextual Logging

### Correlation IDs

Every request MUST have a correlation ID that flows through all layers:

```python
import structlog
from app.shared.telemetry.middleware import get_correlation_id

logger = structlog.get_logger()

async def execute_turn(session_id: str):
    correlation_id = get_correlation_id()
    
    logger = logger.bind(
        correlation_id=correlation_id,
        session_id=session_id
    )
    
    logger.info("Turn execution started")
    
    # Correlation ID automatically flows to all sub-operations
    transcript = await stt_service.transcribe(audio)  # Logs inherit correlation_id
    response = await llm_provider.generate(prompt)     # Logs inherit correlation_id
    
    logger.info("Turn execution completed", duration_ms=234)
```

### Automatic Context Injection

Use middleware to inject common context:

```python
# app/shared/telemetry/middleware.py

import structlog
from starlette.middleware.base import BaseHTTPMiddleware

class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        correlation_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        
        # Bind context vars (thread-safe)
        structlog.contextvars.bind_contextvars(
            correlation_id=correlation_id,
            path=request.url.path,
            method=request.method,
            client_ip=request.client.host,
            user_agent=request.headers.get("user-agent", "unknown")
        )
        
        logger = structlog.get_logger()
        logger.info("Request started")
        
        start_time = time.perf_counter()
        
        try:
            response = await call_next(request)
            duration_ms = (time.perf_counter() - start_time) * 1000
            
            logger.info(
                "Request completed",
                status_code=response.status_code,
                duration_ms=duration_ms
            )
            
            return response
        except Exception as e:
            duration_ms = (time.perf_counter() - start_time) * 1000
            logger.error(
                "Request failed",
                error_type=type(e).__name__,
                error_message=str(e),
                duration_ms=duration_ms,
                exc_info=True
            )
            raise
        finally:
            structlog.contextvars.clear_contextvars()
```

### OpenTelemetry Integration

Logs automatically include trace/span IDs when OpenTelemetry is enabled:

```python
from opentelemetry import trace
import structlog

logger = structlog.get_logger()

async def execute_turn(session_id: str):
    tracer = trace.get_tracer(__name__)
    
    with tracer.start_as_current_span("execute_turn") as span:
        span.set_attribute("session_id", session_id)
        
        # Logger automatically includes trace_id and span_id
        logger.info("Turn execution started")
        
        # ... business logic
        
        logger.info("Turn execution completed")
```

---

## What to Log

### ✅ DO Log

| Category | Examples |
|----------|----------|
| **Request/Response Metadata** | HTTP method, path, status code, duration, client IP |
| **Business Events** | Session started, turn completed, interview ended |
| **Performance Metrics** | Latency, duration, throughput, cache hit rate |
| **Error Conditions** | Exceptions, validation errors, circuit breaker trips |
| **State Transitions** | Session state changes, turn state changes |
| **External Service Calls** | LLM requests, STT calls, TTS calls, DB queries |
| **Authentication Events** | Login success/failure, logout, token refresh, permission denial |
| **Data Mutations** | Create, update, delete operations (log action, not full payload) |
| **Circuit Breaker Events** | Circuit open, half-open, closed, fallback triggered |
| **Rate Limiting** | Rate limit hits, throttling applied |
| **Health Check Results** | Service health status changes |

### ❌ DO NOT Log

| Category | Examples | Why |
|----------|----------|-----|
| **Credentials** | Passwords, API keys, JWT tokens | Security risk |
| **Audio Data** | Raw audio bytes, full audio files | Privacy, size |
| **Full Transcripts** | Complete user answers (in prod) | Privacy (GDPR) |
| **PII** | Email, phone, address (unless anonymized) | Privacy |
| **Large Payloads** | Full JSON bodies >1KB | Log bloat |
| **Credit Card Numbers** | PAN, CVV | PCI DSS violation |
| **Sensitive Context** | Resume content, job descriptions (log IDs only) | Privacy |

### Sanitization

Always sanitize sensitive data before logging:

```python
def sanitize_user_data(data: dict) -> dict:
    """Remove sensitive fields from user data before logging."""
    sensitive_fields = ["password", "token", "api_key", "email", "phone"]
    return {
        k: "***REDACTED***" if k in sensitive_fields else v
        for k, v in data.items()
    }

logger.info("User registered", user_data=sanitize_user_data(user_dict))
```

---

## Error Logging

### Error Context (REQUIRED)

Always include:
- Error type/class
- Error message
- Stack trace (for exceptions)
- Input that caused error (sanitized)
- User/session context
- Retry attempts (if applicable)

```python
try:
    result = await llm_provider.generate(prompt)
except LLMProviderError as e:
    logger.error(
        "LLM generation failed",
        error_type=type(e).__name__,
        error_message=str(e),
        provider=llm_provider.name,
        model=llm_provider.model_name,
        prompt_length=len(prompt),
        max_tokens=llm_provider.max_tokens,
        retry_attempt=retry_count,
        max_retries=max_retries,
        circuit_breaker_state=circuit_breaker.state,
        exc_info=True  # Includes full stack trace
    )
    raise
```

### Error Aggregation

For repeated errors, use error fingerprinting:

```python
import hashlib

def error_fingerprint(error: Exception) -> str:
    """Generate unique fingerprint for error type + location."""
    return hashlib.sha256(
        f"{type(error).__name__}:{error.__traceback__.tb_frame.f_code.co_filename}:{error.__traceback__.tb_lineno}".encode()
    ).hexdigest()[:16]

logger.error(
    "LLM timeout",
    error_fingerprint=error_fingerprint(e),
    # ... other context
)
```

This allows grouping identical errors in log aggregation tools.

---

## Performance Logging

### Slow Operation Detection

Log operations exceeding performance budgets:

```python
import time
from app.config import get_settings

settings = get_settings()

start = time.perf_counter()
result = await stt_service.transcribe(audio)
duration_ms = (time.perf_counter() - start) * 1000

# STT performance budget: 500ms (from PERFORMANCE_BUDGET.md)
if duration_ms > settings.PERFORMANCE_BUDGET_STT_P95:
    logger.warning(
        "STT latency exceeded budget",
        operation="stt_transcription",
        duration_ms=duration_ms,
        budget_ms=settings.PERFORMANCE_BUDGET_STT_P95,
        audio_duration_ms=len(audio) / 16,  # Assuming 16kHz
        model=stt_service.model_name,
        breach_percentage=(duration_ms / settings.PERFORMANCE_BUDGET_STT_P95 - 1) * 100
    )
```

### Latency Breakdown Logging

For complex operations, log sub-operation latencies:

```python
async def execute_turn(session_id: str):
    logger.info("Turn execution started")
    
    timings = {}
    
    # STT
    start = time.perf_counter()
    transcript = await stt_service.transcribe(audio)
    timings["stt_ms"] = (time.perf_counter() - start) * 1000
    
    # LLM
    start = time.perf_counter()
    response = await llm_provider.generate(prompt)
    timings["llm_ms"] = (time.perf_counter() - start) * 1000
    
    # TTS
    start = time.perf_counter()
    audio_output = await tts_service.synthesize(response)
    timings["tts_ms"] = (time.perf_counter() - start) * 1000
    
    logger.info(
        "Turn execution completed",
        total_duration_ms=sum(timings.values()),
        **timings
    )
```

---

## Log Sampling

For high-volume logs, use sampling to reduce cost:

```python
import random

# Sample 1% of audio chunk logs (DEBUG level)
if logger.isEnabledFor(logging.DEBUG) and random.random() < 0.01:
    logger.debug(
        "Audio chunk received",
        chunk_size=len(chunk),
        sample_rate=16000,
        channels=1
    )

# Always log errors (no sampling)
if error_occurred:
    logger.error("Audio processing failed", ...)
```

### Adaptive Sampling

Sample more aggressively during high load:

```python
def get_sample_rate() -> float:
    """Return sampling rate based on current load."""
    active_connections = get_active_websocket_connections()
    
    if active_connections < 100:
        return 1.0  # Log 100%
    elif active_connections < 500:
        return 0.1  # Log 10%
    else:
        return 0.01  # Log 1%

if random.random() < get_sample_rate():
    logger.debug("Low-priority debug log")
```

---

## Log Retention

| Environment | Retention Period | Storage | Cost Optimization |
|-------------|------------------|---------|-------------------|
| **Development** | 7 days | Local | Delete after 7 days |
| **Staging** | 30 days | CloudWatch / Loki | Compress after 7 days |
| **Production** | 90 days | S3 + CloudWatch | Compress after 14 days, archive to S3 after 30 days |

### Log Archival Strategy

```
Day 0-14:   Hot storage (CloudWatch) — queryable in real-time
Day 15-30:  Warm storage (compressed CloudWatch) — queryable with delay
Day 31-90:  Cold storage (S3 Glacier) — manual retrieval required
Day 90+:    Deleted (except compliance logs: 7 years)
```

---

## Security Logging

### Authentication Events (ALWAYS LOG)

```python
# Login success
logger.info(
    "User login successful",
    user_id=user.id,
    login_method="jwt",
    ip_address=request.client.host,
    user_agent=request.headers.get("user-agent")
)

# Login failure
logger.warning(
    "User login failed",
    email=email,  # OK to log email on failure for security monitoring
    reason="invalid_password",
    ip_address=request.client.host,
    failed_attempt_count=get_failed_attempts(email)
)

# Suspicious activity
if failed_attempts > 5:
    logger.error(
        "Potential brute force attack",
        email=email,
        ip_address=request.client.host,
        failed_attempts=failed_attempts,
        time_window_minutes=5
    )
```

### Authorization Failures (ALWAYS LOG)

```python
logger.warning(
    "Authorization denied",
    user_id=user.id,
    requested_resource=f"/sessions/{session_id}",
    required_permission="session:read",
    user_permissions=user.permissions
)
```

---

## Structured Logging Configuration

### Structlog Setup

```python
# app/shared/telemetry/logging.py

import structlog
import logging
import sys

def configure_logging(environment: str):
    """Configure structlog with best practices."""
    
    # Processors pipeline
    processors = [
        structlog.contextvars.merge_contextvars,  # Merge context vars
        structlog.stdlib.add_log_level,           # Add log level
        structlog.stdlib.add_logger_name,         # Add logger name
        structlog.processors.TimeStamper(fmt="iso", utc=True),  # ISO 8601 timestamps
        structlog.processors.StackInfoRenderer(),  # Render stack info
        structlog.processors.format_exc_info,      # Format exceptions
        structlog.processors.UnicodeDecoder(),     # Decode unicode
    ]
    
    if environment == "dev":
        # Pretty console output for development
        processors.append(structlog.dev.ConsoleRenderer())
    else:
        # JSON output for production
        processors.append(structlog.processors.JSONRenderer())
    
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Configure stdlib logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=logging.INFO if environment == "prod" else logging.DEBUG,
    )
```

---

## Monitoring & Alerting

### Log-Based Alerts

| Alert | Condition | Severity | Action |
|-------|-----------|----------|--------|
| **High Error Rate** | error_rate > 1% for 5 min | Critical | Page on-call |
| **LLM Provider Down** | All LLM providers failing | Critical | Page on-call + enable fallback |
| **Slow API Responses** | p95 latency > 2s for 10 min | Warning | Investigate |
| **Failed Login Spike** | Failed logins > 100/min | Warning | Potential attack |
| **Circuit Breaker Open** | Circuit open for >5 min | Warning | Investigate upstream |

### Log Metrics Extraction

Use log-based metrics for alerting (Prometheus + Loki):

```promql
# Error rate alert
rate(log_messages_total{level="error"}[5m]) > 0.01

# Slow operation alert
histogram_quantile(0.95, rate(operation_duration_seconds_bucket[10m])) > 2
```

---

## Best Practices Summary

1. **Always use structured logging (JSON)** — Never use `print()` statements
2. **Include correlation IDs** — Essential for distributed tracing
3. **Sanitize sensitive data** — Never log passwords, tokens, PII
4. **Log at appropriate levels** — Don't log INFO as ERROR
5. **Include context** — session_id, user_id, operation metadata
6. **Log errors with stack traces** — `exc_info=True` for exceptions
7. **Use sampling for high-volume logs** — Reduce cost without losing visibility
8. **Monitor log-based metrics** — Alert on error rates, latency breaches
9. **Rotate and archive logs** — Comply with retention policies
10. **Test logging in CI** — Validate log format and required fields

---

*Logs are the lifeline of production systems. Invest in comprehensive, structured, secure logging from day one.*
