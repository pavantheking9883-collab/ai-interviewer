# ADR-0006: Microsoft Edge TTS for Text-to-Speech

**Status:** Accepted  
**Date:** 2026-07-05  
**Decision Makers:** Architecture Team  

## Context

The AI interviewer must speak using natural, human-quality neural voices. TTS requirements:
- First audio chunk ≤300ms after text received
- Neural voice quality (natural prosody, not robotic)
- Multiple voice options for different interviewer personas
- Streaming synthesis (chunks, not batch)
- Zero API key required for development
- Free or very low cost

## Decision

Use **Microsoft Edge TTS** (`edge-tts` Python library) as the primary TTS provider.

## Evaluation Matrix

| Provider | Voice Quality | First Chunk | Cost | API Key | Streaming |
|---|---|---|---|---|---|
| **Edge TTS** | ✅ Neural | ~300ms | Free | ❌ None | ✅ Chunks |
| Google Cloud TTS | ✅ Neural | ~200ms | $16/1M chars | ✅ Required | ✅ |
| AWS Polly (Neural) | ✅ Neural | ~250ms | $16/1M chars | ✅ Required | ✅ |
| ElevenLabs | ⭐ Best | ~200ms | $22/mo+ | ✅ Required | ✅ |
| OpenAI TTS | ✅ Neural | ~300ms | $15/1M chars | ✅ Required | ✅ |
| Coqui TTS | ⚠️ Good | ~500ms | Free | ❌ None | ⚠️ |
| Piper TTS | ⚠️ Good | ~200ms | Free | ❌ None | ✅ Self-host |

## Why Edge TTS

1. **Zero cost for MVP**: No API key, no billing — enables fast iteration
2. **Neural quality**: Microsoft's production neural voices (same as Azure TTS)
3. **Streaming**: `edge-tts` library yields audio chunks as they are synthesized
4. **Rich voice catalog**: 300+ voices across languages and personas
5. **Swappable**: Our `TTSProvider` port means swapping to ElevenLabs is a config change

## Persona Voice Assignments

```python
PERSONA_VOICES = {
    "default":         "en-US-AriaNeural",      # Warm, approachable
    "senior_engineer": "en-US-GuyNeural",       # Confident, assertive
    "hr_manager":      "en-US-JennyNeural",     # Professional, friendly
    "eng_manager":     "en-US-DavisNeural",     # Authoritative
    "behavioral":      "en-US-SaraNeural",      # Empathetic
    "technical":       "en-US-TonyNeural",      # Clear, precise
}
```

## Sentence-Buffered Streaming

TTS does not wait for full LLM response. Tokens are buffered until a sentence boundary, then synthesized and streamed immediately:

```
LLM tokens: "Tell me" → "about" → "a time" → "you led" → "a project."
                                                                   ↑
                                              Sentence boundary detected
                                              → Synthesize immediately
                                              → Stream MP3 chunks
```

First audio arrives while LLM is still generating the second sentence.

## Known Limitations

1. **Network dependency**: Edge TTS requires internet access; offline deployments need Piper TTS or Coqui
2. **Rate limits**: Edge TTS is a free service — production at scale may hit limits; Azure TTS is the paid upgrade path (same API, same voices)
3. **No SSML control**: Limited prosody customization vs. Azure TTS direct

## Migration Path

When scaling beyond Edge TTS limits:
1. `TTS_PROVIDER=azure_tts` → swap adapter, zero business logic changes
2. Alternatively: `TTS_PROVIDER=elevenlabs` for premium voice quality
3. Self-hosted: `TTS_PROVIDER=piper` for full privacy deployments

## Consequences

- Zero TTS cost during development and early production
- Neural voice quality on par with paid services
- Provider independence maintained through `TTSProvider` port
- Future upgrade is a config-only change
