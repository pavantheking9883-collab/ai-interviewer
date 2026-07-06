# Performance Budget Specification

**AI Interview Platform — Backend**  
**Version:** 1.0.0 | **Status:** Enforced | **Owner:** Performance Engineer

---

## Overview

Every implementation phase MUST be validated against the budgets defined here before merge. No performance regression is acceptable. Budget violations block deployment.

---

## 1. Voice Pipeline Budgets

### 1.1 Voice Activity Detection (VAD)

| Metric | Budget | Critical Threshold | Measurement Point |
|--------|--------|--------------------|-------------------|
| Latency per frame | ≤ 20ms | > 50ms → ALERT | `vad_latency_ms` histogram |
| False positive rate | < 1% | > 5% → ALERT | Silence test suite |
| False negative rate | < 2% | > 10% → ALERT | Speech test suite |
| Cold start (ONNX load) | ≤ 500ms | > 2000ms → ALERT | Startup probe |
| Memory footprint | ≤ 50MB | > 200MB → ALERT | Container metrics |

**Test method:**
```python
# tests/performance/test_vad_budget.py
async def test_vad_latency_budget():
    vad = create_vad_provider(settings)
    frame = generate_pcm16_frame(duration_ms=30)
    
    latencies = []
    for _ in range(100):
        start = time.perf_counter()
        await vad.detect_speech(frame)
        latencies.append((time.perf_counter() - start) * 1000)
    
    p95 = statistics.quantiles(latencies, n=20)[18]  # 95th percentile
    assert p95 <= 20, f"VAD P95 latency {p95:.1f}ms exceeds 20ms budget"
```

---

### 1.2 Speech-to-Text (STT)

| Metric | Budget | Critical Threshold | Measurement Point |
|--------|--------|--------------------|-------------------|
| First partial transcript | ≤ 500ms after speech_start | > 1000ms → ALERT | `stt_first_partial_ms` |
| Final transcript (from speech_end) | ≤ 1000ms | > 2000ms → ALERT | `stt_final_result_ms` |
| Word Error Rate (WER) English quiet | ≤ 6% (medium model) | > 15% → ALERT | Weekly accuracy test |
| Word Error Rate noisy environment | ≤ 12% | > 25% → ALERT | Noise injection test |
| GPU utilization (1 worker, 20 sessions) | ≤ 85% | > 95% → SCALE | GPU metrics |
| Worker queue depth | ≤ 10 | > 50 → SCALE | Redis Stream length |

**Benchmark audio set:** 50 pre-recorded English interview answers (5–30 seconds each), stored in `tests/fixtures/audio/`.

---

### 1.3 Audio Transport

| Metric | Budget | Critical Threshold | Measurement Point |
|--------|--------|--------------------|-------------------|
| Frame receive latency (client→Redis) | ≤ 50ms | > 200ms → ALERT | WS handler timing |
| Frame loss rate | < 0.1% | > 1% → ALERT | Sequence validation |
| Audio buffer depth (Redis Stream) | ≤ 5 frames | > 20 → ALERT | Stream monitoring |
| Out-of-order frame rate | < 0.5% | > 5% → ALERT | Sequence validator |

---

## 2. LLM Budgets

### 2.1 Request Lifecycle

| Metric | Budget | Critical Threshold | Measurement Point |
|--------|--------|--------------------|-------------------|
| Prompt construction time | ≤ 100ms | > 500ms → ALERT | `prompt_build_ms` |
| Time to first token (Gemini) | ≤ 700ms | > 1500ms → ALERT | `llm_first_token_ms` |
| Time to first token (Ollama GPU) | ≤ 1000ms | > 2000ms → ALERT | `llm_first_token_ms` |
| Average response generation | ≤ 2000ms | > 4000ms → ALERT | `llm_response_ms` |
| Structured generate (scoring) | ≤ 3000ms | > 6000ms → ALERT | `llm_structured_ms` |
| Token throughput | ≥ 50 tokens/s | < 20 → ALERT | Token counter |
| Request timeout | 30s hard limit | — | Config enforced |

### 2.2 Reliability

| Metric | Budget | Critical Threshold | Measurement Point |
|--------|--------|--------------------|-------------------|
| Success rate | ≥ 99% | < 97% → CIRCUIT OPEN | `llm_success_rate` |
| Retry rate | < 5% | > 15% → ALERT | `llm_retries_total` |
| Fallback activation rate | < 1% | > 5% → ALERT | `llm_fallbacks_total` |
| Circuit breaker trips/hour | 0 | > 2/hour → PAGER | CB state gauge |

---

## 3. Text-to-Speech Budgets

| Metric | Budget | Critical Threshold | Measurement Point |
|--------|--------|--------------------|-------------------|
| Time to first audio chunk | ≤ 300ms | > 800ms → ALERT | `tts_first_chunk_ms` |
| Complete synthesis (typical question) | ≤ 1000ms | > 2500ms → ALERT | `tts_complete_ms` |
| Audio gap between sentences | ≤ 50ms | > 200ms → ALERT | Client-side measurement |
| Synthesis failure rate | < 0.1% | > 1% → ALERT | `tts_errors_total` |

---

## 4. End-to-End Conversation Latency

**Definition:** Time from client sending `audio_end` event to client receiving first TTS `audio_chunk` from AI response.

```
audio_end received
      ↓
  [STT processing]
      ↓
  [Context Enrichment]
      ↓
  [Prompt Building]
      ↓
  [LLM first token]
      ↓
  [TTS first chunk]
      ↓
first audio_chunk sent to client
```

| Metric | Target | Maximum | SLA |
|--------|--------|---------|-----|
| P50 end-to-end latency | ≤ 1800ms | — | — |
| P95 end-to-end latency | ≤ 2500ms | — | Target |
| P99 end-to-end latency | ≤ 4000ms | — | Maximum |
| P100 (worst case) | ≤ 8000ms | — | No SLA |

**Component breakdown target:**

```
STT final transcript:        ≤ 1000ms   (40% of budget)
Context enrichment:          ≤  50ms    ( 2% of budget)
Prompt construction:         ≤  100ms   ( 4% of budget)
LLM first token:             ≤  700ms   (28% of budget)
TTS first chunk:             ≤  300ms   (12% of budget)
WS serialization/delivery:   ≤  100ms   ( 4% of budget)
────────────────────────────────────────
Total P95 target:            ≤ 2250ms   (10% headroom to 2500ms)
```

---

## 5. Database Budgets

| Query Type | Budget | Critical Threshold | Index Required |
|-----------|--------|--------------------|----------------|
| Simple lookup (by ID) | ≤ 10ms | > 50ms → ALERT | Primary key |
| User session list | ≤ 50ms | > 200ms → ALERT | `idx_sessions_user_id` |
| Full session load (with joins) | ≤ 200ms | > 500ms → ALERT | Composite index |
| Score aggregate computation | ≤ 200ms | > 500ms → ALERT | `idx_scores_session` |
| Report generation query | ≤ 500ms | > 2000ms → ALERT | Multiple indexes |
| History pagination | ≤ 50ms | > 200ms → ALERT | `created_at` index |

**Connection pool health:**

| Metric | Budget | Critical Threshold |
|--------|--------|--------------------|
| Pool utilization | ≤ 70% | > 90% → ALERT |
| Connection wait time | ≤ 10ms | > 100ms → ALERT |
| Active connections | ≤ pool_size | > max_overflow → CRITICAL |

---

## 6. Memory & Cache Budgets

| Operation | Budget | Critical Threshold |
|-----------|--------|--------------------|
| Context window retrieval | ≤ 50ms | > 200ms → ALERT |
| Context enrichment (full) | ≤ 100ms | > 300ms → ALERT |
| Conversation turn add | ≤ 5ms | > 20ms → ALERT |
| Session state load | ≤ 10ms | > 50ms → ALERT |
| Token count estimation | ≤ 5ms | > 20ms → ALERT |
| Summary generation (LLM) | ≤ 3000ms | > 8000ms → ALERT |

---

## 7. WebSocket Budgets

| Metric | Budget | Critical Threshold |
|--------|--------|--------------------|
| Connection establishment | ≤ 100ms | > 500ms → ALERT |
| JWT validation | ≤ 10ms | > 50ms → ALERT |
| Event serialization | ≤ 20ms | > 100ms → ALERT |
| Message delivery (event) | ≤ 50ms | > 200ms → ALERT |
| Binary frame delivery | ≤ 30ms | > 100ms → ALERT |
| Reconnect (grace period) | ≤ 2s | > 10s → ALERT |
| Heartbeat interval | 30s | > 60s → DISCONNECT |
| Concurrent connections per worker | ≤ 500 | > 800 → SCALE |

---

## 8. Quality of Service (QoS) Metrics

| Metric | Target | Minimum Acceptable | Measurement |
|--------|--------|--------------------|-------------|
| STT Accuracy (WER English quiet) | ≥ 95% (WER ≤5%) | ≥ 88% (WER ≤12%) | Weekly benchmark |
| Audio Drop Rate | < 0.1% | < 1% | Frame sequence counter |
| WebSocket Disconnect Rate | < 0.5% | < 2% | Session completion rate |
| LLM Success Rate | ≥ 99% | ≥ 97% | Request success counter |
| API Error Rate (5xx) | < 0.1% | < 1% | HTTP error rate |
| Report Generation Success | ≥ 99.5% | ≥ 98% | Report completion rate |
| Interview Completion Rate | ≥ 90% | ≥ 80% | Session status tracking |
| Reconnect Success Rate | ≥ 98% | ≥ 95% | Grace period recovery |

---

## 9. Capacity Planning

### Concurrent Session Targets

| Environment | Target Sessions | STT Workers | LLM Requests/s | Redis Memory |
|-------------|-----------------|-------------|----------------|--------------|
| Development | 1–5 | 1 (CPU) | 5 | 64MB |
| Staging | 50 | 2 (CPU) | 50 | 128MB |
| Production MVP | 500 | 2 (GPU) | 500 | 256MB |
| Production Scale | 2000 | 8 (GPU) | 2000 | 1GB |

### Resource Utilization Targets

| Resource | Target | Alert | Action |
|----------|--------|-------|--------|
| API CPU | ≤ 60% | > 80% | Scale out |
| WS CPU | ≤ 60% | > 80% | Scale out |
| STT GPU | ≤ 70% | > 85% | Add GPU worker |
| Redis CPU | ≤ 50% | > 70% | Optimize queries |
| PostgreSQL CPU | ≤ 40% | > 70% | Query optimize / read replica |
| Network bandwidth | ≤ 500Mbps | > 800Mbps | CDN / compress |

---

## 10. Performance Validation in Each Phase

Every implementation phase MUST include performance tests before merge:

```python
# Mandatory performance test structure for each phase
class TestPhasePerformanceBudget:
    """
    MANDATORY: Each phase must validate its contribution to performance budgets.
    Fail = no merge.
    """
    
    async def test_operation_p95_within_budget(self):
        """P95 latency within allocated budget."""
        ...
    
    async def test_concurrent_operation_no_degradation(self):
        """10 concurrent operations; P95 ≤ 2x single-threaded budget."""
        ...
    
    async def test_error_rate_within_budget(self):
        """Error rate < 1% under normal load."""
        ...
```

### Phase → Budget Responsibility Mapping

| Phase | Budget Owner | Validated Budgets |
|-------|-------------|-------------------|
| Phase 4 (WebSocket) | WebSocket budgets | Connection, serialization |
| Phase 5 (Audio) | Audio transport | Frame latency, drop rate |
| Phase 6 (VAD) | VAD budgets | Frame latency, accuracy |
| Phase 7 (STT) | STT budgets | Transcript latency, WER |
| Phase 8 (Memory) | Cache budgets | Context retrieval |
| Phase 9 (LLM) | LLM budgets | First token, reliability |
| Phase 10 (Prompts) | LLM budgets | Prompt build time |
| Phase 11 (Orchestrator) | E2E budgets | Full pipeline P95 |
| Phase 16 (TTS) | TTS budgets | First chunk latency |

---

## 11. Performance Test Infrastructure

### Benchmark Fixtures

```
tests/
├── fixtures/
│   ├── audio/
│   │   ├── silence_5s.wav        # VAD false positive test
│   │   ├── speech_5s.wav         # Short answer
│   │   ├── speech_15s.wav        # Typical answer
│   │   ├── speech_30s.wav        # Long answer
│   │   ├── noisy_speech.wav      # Background noise test
│   │   └── accented_speech.wav   # Accent robustness test
│   ├── prompts/
│   │   ├── short_prompt.txt      # 500 tokens
│   │   ├── medium_prompt.txt     # 1500 tokens
│   │   └── full_context.txt      # 3700 tokens (budget limit)
│   └── resumes/
│       ├── junior_resume.pdf
│       ├── senior_resume.pdf
│       └── complex_resume.pdf
├── performance/
│   ├── conftest.py               # Performance test fixtures
│   ├── test_vad_performance.py
│   ├── test_stt_performance.py
│   ├── test_llm_performance.py
│   ├── test_tts_performance.py
│   ├── test_e2e_latency.py
│   └── test_database_performance.py
```

### Running Performance Tests

```bash
# Run all performance tests
pytest tests/performance/ -v -m performance

# Run with budget enforcement (fails on violation)
pytest tests/performance/ -v --budget-enforcement

# Generate performance report
pytest tests/performance/ -v --html=reports/performance.html
```

---

## 12. Performance Monitoring in Production

### Key Prometheus Metrics to Expose

```python
# app/shared/telemetry/metrics.py  (Phase 4+ implementation)

METRICS = {
    # Histograms (latency distributions)
    "vad_latency_ms":          Histogram("vad_latency_milliseconds"),
    "stt_first_partial_ms":    Histogram("stt_first_partial_milliseconds"),
    "stt_final_result_ms":     Histogram("stt_final_result_milliseconds"),
    "llm_first_token_ms":      Histogram("llm_first_token_milliseconds"),
    "llm_response_ms":         Histogram("llm_response_milliseconds"),
    "tts_first_chunk_ms":      Histogram("tts_first_chunk_milliseconds"),
    "turn_total_ms":           Histogram("turn_total_milliseconds"),
    "context_enrichment_ms":   Histogram("context_enrichment_milliseconds"),
    "prompt_build_ms":         Histogram("prompt_build_milliseconds"),
    "db_query_ms":             Histogram("db_query_milliseconds", ["query_type"]),
    
    # Counters (rates)
    "llm_requests_total":      Counter("llm_requests_total", ["provider", "status"]),
    "llm_retries_total":       Counter("llm_retries_total", ["provider"]),
    "llm_fallbacks_total":     Counter("llm_fallbacks_total"),
    "stt_requests_total":      Counter("stt_requests_total", ["status"]),
    "tts_requests_total":      Counter("tts_requests_total", ["status"]),
    "ws_events_total":         Counter("ws_events_total", ["event_type"]),
    "sessions_started_total":  Counter("sessions_started_total"),
    "sessions_completed_total": Counter("sessions_completed_total"),
    "audio_frames_total":      Counter("audio_frames_total", ["status"]),
    
    # Gauges (current state)
    "sessions_active":         Gauge("sessions_active"),
    "stt_queue_depth":         Gauge("stt_queue_depth"),
    "llm_circuit_breaker":     Gauge("llm_circuit_breaker_open", ["provider"]),
    "ws_connections_active":   Gauge("ws_connections_active"),
    "db_pool_utilization":     Gauge("db_pool_utilization_percent"),
}
```

### Alert Thresholds (Prometheus Rules)

```yaml
# infra/prometheus/alert_rules.yml
groups:
  - name: performance_budget
    rules:
      - alert: E2ELatencyBudgetExceeded
        expr: histogram_quantile(0.95, turn_total_milliseconds_bucket) > 4000
        for: 2m
        labels: { severity: critical }
        annotations:
          summary: "P95 turn latency exceeds 4s maximum budget"

      - alert: LLMFirstTokenBudgetExceeded
        expr: histogram_quantile(0.95, llm_first_token_milliseconds_bucket) > 1500
        for: 2m
        labels: { severity: warning }

      - alert: STTLatencyBudgetExceeded
        expr: histogram_quantile(0.95, stt_final_result_milliseconds_bucket) > 2000
        for: 2m
        labels: { severity: warning }

      - alert: LLMSuccessRateCritical
        expr: rate(llm_requests_total{status="success"}[5m]) / rate(llm_requests_total[5m]) < 0.97
        for: 1m
        labels: { severity: critical }

      - alert: AudioDropRateHigh
        expr: rate(audio_frames_total{status="dropped"}[5m]) / rate(audio_frames_total[5m]) > 0.01
        for: 1m
        labels: { severity: warning }
```

---

*Performance budgets are contractual. Every engineer on this project is responsible for not regressing them.*  
*Last reviewed: 2026-07-05 | Next review: After Phase 7 (STT) implementation*
