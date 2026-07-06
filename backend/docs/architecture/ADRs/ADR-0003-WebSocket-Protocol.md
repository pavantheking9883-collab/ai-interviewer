# ADR-0003: WebSocket Protocol Design

**Status:** Accepted  
**Date:** 2026-07-05  
**Decision Makers:** Architecture Team  

## Context

The voice interview experience requires real-time bidirectional communication for:
- Streaming PCM16 audio chunks (client → server)
- Streaming TTS MP3 audio chunks (server → client)
- Event signaling: transcripts, thinking states, errors
- Session control: pause, resume, end

We need a transport protocol that handles high-frequency binary frames and JSON events on the same connection.

## Decision

Use **two separate WebSocket connections per session**:

1. **Event WebSocket** (`/ws/interview/{session_id}`) — JSON text frames only  
2. **Audio WebSocket** (`/ws/audio/{session_id}`) — binary frames + audio_chunk events

## Rationale: Two Connections vs One

| Concern | Two WS | Single WS |
|---|---|---|
| Binary/text mixing | ✅ Clean separation | ⚠️ Type-checking every frame |
| Audio backpressure | ✅ Isolated queue | ❌ Blocks control events |
| Reconnect granularity | ✅ Reconnect audio only | ❌ Full reconnect on audio drop |
| Server routing | ✅ Different handlers | ❌ Giant if/else per frame type |
| Network bandwidth | ✅ Audio on faster path | ✅ Same |

## Protocol Specification

### Event Envelope (JSON)
Every text event MUST use:
```json
{
  "event":      "string",
  "session_id": "uuid",
  "timestamp":  "ISO-8601",
  "seq":        0,
  "payload":    {}
}
```

### Binary Audio Frame (8-byte header + PCM16 payload)
```
Bytes 0–3:  seq_no        (uint32, big-endian)
Bytes 4–7:  flags         (uint32: bit-0 = is_last_frame)
Bytes 8+:   PCM16 payload (16kHz, mono, 16-bit signed LE)
Max frame:  64KB
Chunk size: 2560 bytes = 160ms of audio
```

### Authentication
- WS JWT passed as query param `?token=<jwt>` (browsers cannot set headers during upgrade)
- Token is short-lived (5 min), session-bound, single-use intent
- Server rejects upgrade with HTTP 403 if token invalid/expired

### Reconnect Strategy
- Server holds session state in Redis during 60-second grace period
- Client re-requests fresh WS token via REST, reconnects with same session_id
- Server restores state from Redis; sends last question again

## Alternatives Considered

- **SSE (Server-Sent Events)**: Unidirectional only — rejected (need audio upload)
- **HTTP Polling**: 500ms latency unacceptable for voice UX — rejected
- **gRPC streaming**: Binary-efficient but adds proto compilation; no browser native support — rejected for MVP
- **Single WebSocket**: Simpler but audio backpressure blocks control events — rejected

## Consequences

- Audio and event reconnection are independent (better resilience)
- Server must manage two connection handles per session in `ConnectionManager`
- Mobile clients must maintain two concurrent connections (Flutter handles this natively)
