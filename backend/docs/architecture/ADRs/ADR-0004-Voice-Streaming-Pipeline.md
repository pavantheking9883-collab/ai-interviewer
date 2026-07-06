# ADR-0004: Real-Time Voice Streaming Pipeline

**Status:** Accepted  
**Date:** 2026-07-05  
**Decision Makers:** Architecture Team, Performance Engineer  

## Context

The core user experience is voice-to-voice conversation with an AI interviewer. The end-to-end latency target is ≤2.5 seconds from the user finishing speaking to the AI beginning to speak. This requires every stage of the pipeline to be optimized for streaming rather than batch processing.

## Decision

Implement a **streaming pipeline** with the following stages, each passing data to the next without waiting for completion:

```
Mic Audio (PCM16 chunks)
    ↓  [binary WebSocket frames]
VAD (Silero ONNX, ≤20ms/frame)
    ↓  [speech frames only → Redis Stream]
STT (Faster-Whisper, GPU worker)
    ↓  [partial transcripts → Redis Pub/Sub]
Context Enricher (parallel Redis reads, ≤50ms)
    ↓
Prompt Builder (pure string ops, ≤10ms)
    ↓
LLM (streaming token output, first token ≤700ms)
    ↓  [token stream — sentence buffered]
TTS (Edge TTS, first chunk ≤300ms)
    ↓  [MP3 chunks → binary WebSocket frames]
Speaker (Flutter just_audio streaming)
```

## Key Design Decisions

### 1. STT as Separate Worker Process
Faster-Whisper is CPU/GPU intensive. Running it in the WS handler would block the event loop.
**Decision:** STT runs as a separate worker pool communicating via Redis Streams.

```
WS Worker   →  [audio:session:{id} Redis Stream]  →  STT Worker
STT Worker  →  [transcript:session:{id} Pub/Sub]  →  WS Worker
```

### 2. Sentence-Buffered TTS Streaming
Do not wait for full LLM response before starting TTS synthesis.
**Decision:** Buffer LLM tokens until a sentence boundary (`.`, `!`, `?`), synthesize that sentence, stream audio chunks immediately. First audio arrives before LLM finishes.

### 3. VAD Before STT
Do not send silent frames to Faster-Whisper.
**Decision:** Silero VAD (ONNX, ~15ms/frame) filters silence before STT. Reduces STT input by ~40%, cutting transcription time proportionally.

### 4. Fire-and-Forget Side Effects
Scoring, evaluation, emotion analysis, and analytics must NOT block the conversation turn.
**Decision:** All post-turn processing runs as `asyncio.create_task()` — fire-and-forget with independent error handling.

### 5. Audio Format
- **Client → Server:** PCM16, 16kHz, mono (raw, no encoding overhead)
- **Server → Client:** MP3 (compressed for bandwidth efficiency in TTS delivery)
- **Internal processing:** PCM16 WAV (Faster-Whisper input format)

## Latency Budget

| Stage | Budget | Mechanism |
|---|---|---|
| VAD per frame | ≤20ms | ONNX inference |
| STT first partial | ≤500ms | Stream transcription |
| STT final | ≤1000ms | After speech_end |
| Context Enricher | ≤50ms | Parallel Redis reads |
| Prompt Build | ≤10ms | String template ops |
| LLM first token | ≤700ms | Gemini streaming |
| TTS first chunk | ≤300ms | Sentence-buffered synthesis |
| WS serialization | ≤20ms | JSON + binary framing |
| **Total (target)** | **≤2500ms** | Pipeline parallelism |
| **Total (maximum)** | **≤4000ms** | Degraded conditions |

## Alternatives Considered

- **Batch processing** (wait for complete audio, then process): 5–8s latency — rejected
- **Client-side STT**: Privacy concerns, device variance, offline dependency — rejected for MVP
- **WebRTC**: Better NAT traversal but complex server infrastructure — future consideration
- **Synchronous TTS** (wait for full LLM response): Adds 1–2s unnecessary latency — rejected
