# ADR-0005: Faster-Whisper for Speech-to-Text

**Status:** Accepted  
**Date:** 2026-07-05  
**Decision Makers:** Architecture Team  

## Context

We need a Speech-to-Text engine that achieves ≥95% word error rate accuracy for English, delivers final transcripts within 1 second of speech ending, runs cost-free (no per-API-call charges), and can operate on-premises for privacy-sensitive deployments.

## Decision

Use **faster-whisper** (CTranslate2-optimized OpenAI Whisper) as the primary STT provider.

## Evaluation Matrix

| Engine | WER (English) | Latency | Cost | Self-Host | Privacy |
|---|---|---|---|---|---|
| **Faster-Whisper (medium)** | ~6% | ~1.5s (CPU) / ~0.5s (GPU) | Free | ✅ | ✅ |
| OpenAI Whisper API | ~5% | ~1.0s | $0.006/min | ❌ | ⚠️ |
| Google Speech-to-Text | ~7% | ~0.8s | $0.016/min | ❌ | ❌ |
| Azure Speech | ~6% | ~0.8s | $0.016/min | ❌ | ⚠️ |
| Deepgram Nova-2 | ~5% | ~0.3s | $0.0043/min | ❌ | ⚠️ |
| Whisper.cpp | ~6% | ~2.0s (CPU) | Free | ✅ | ✅ |

## Model Selection Guide

```
Environment       Model     VRAM   WER    Latency (15s audio)
─────────────────────────────────────────────────────────────
Development       tiny      1GB    ~15%   ~0.3s (CPU)
Budget Production base      1GB    ~12%   ~0.5s (CPU)
Standard Prod     small     2GB    ~9%    ~0.8s (CPU)
Recommended Prod  medium    5GB    ~6%    ~1.5s (CPU) / 0.5s (GPU)
Premium Quality   large-v3  10GB   ~4%    ~3.0s (CPU) / 1.0s (GPU)
```

**Default:** `WHISPER_MODEL_SIZE=medium` (best accuracy/cost/latency balance)

## Key Configuration

```bash
# Performance-optimized settings
WHISPER_COMPUTE_TYPE=int8       # CPU: int8 quantization (2x faster, minimal WER impact)
WHISPER_COMPUTE_TYPE=float16    # GPU: half precision (2x faster than float32)
WHISPER_WORD_TIMESTAMPS=true    # Required for emotion engine speaking pace analysis
WHISPER_BEAM_SIZE=5             # Balance between accuracy and speed
```

## Deployment Architecture

Faster-Whisper runs as **independent worker containers** separate from the WebSocket service:

```
WS Service (stateless, CPU)    STT Workers (GPU-enabled)
        │                              │
        ├─ XADD ──────────────────────►│ Redis Stream: audio:{session_id}
        │                              │
        │◄─ Pub/Sub ───────────────────┤ Redis Channel: transcript:{session_id}
```

- 1 GPU worker handles ~20 concurrent transcription streams
- Scale STT workers independently based on GPU utilization
- STT workers are stateless — any worker processes any session
- Cold start: model loads in ~5s; pre-warm on container start

## Alternatives Not Selected

- **Deepgram**: Best latency but per-minute cost, data leaves premises — rejected for privacy use cases
- **whisper.cpp**: Slower on CPU, no streaming support — rejected
- **AssemblyAI**: API-only, cost, no self-hosting — rejected
- **Vosk**: Open source, offline, but lower accuracy (~12% WER) — rejected

## Consequences

- **Privacy**: All audio processed on-premise; no data sent to external STT APIs
- **Cost**: Zero per-minute STT cost in self-hosted deployment
- **Latency**: Medium model achieves our 1s target on GPU; 1.5s on CPU (acceptable fallback)
- **WER**: ~6% WER matches or exceeds commercial APIs
- **Provider swap**: `STT_PROVIDER=faster_whisper` in config; interface enables future swap
