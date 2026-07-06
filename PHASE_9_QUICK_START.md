# Phase 9: Quick Start Guide

## Installation

```bash
# Install dependencies
pip install faster-whisper

# Or install from requirements
pip install -r requirements.txt
```

## Configuration

### Environment Variables (Optional)

```bash
# Model
export WHISPER_MODEL=tiny              # tiny, base, small, medium, large-v3
export WHISPER_DEVICE=cpu              # cpu, cuda, mps

# Performance
export WHISPER_CPU_THREADS=4
export WHISPER_BEAM_SIZE=5
export WHISPER_TEMPERATURE=0.0

# Language
export WHISPER_LANGUAGE=auto           # auto, en, te, hi

# Quality
export WHISPER_CONFIDENCE_THRESHOLD=0.5

# Concurrency
export WHISPER_WORKER_THREADS=4
```

## Basic Usage

### Single Segment Recognition

```python
from app.infrastructure.stt import SpeechRecognitionService
from app.infrastructure.audio.vad_segmenter import SpeechSegment
import numpy as np

# Initialize
service = SpeechRecognitionService()
await service.initialize()

# Create segment (from Phase 8 VAD)
segment = SpeechSegment(
    stream_id="stream_123",
    session_id="session_456",
    segment_id="seg_001",
    audio_data=np.array([...], dtype=np.float32),  # Audio at 16kHz
    duration_ms=5000,
)

# Recognize
result = await service.recognize(segment)

if result.success:
    print(f"Text: {result.transcript.text}")
    print(f"Language: {result.transcript.language}")
    print(f"Confidence: {result.transcript.confidence:.2%}")
    print(f"Latency: {result.transcript.metadata.processing_time_ms:.0f}ms")
else:
    print(f"Error: {result.error.error_code}")

# Cleanup
await service.shutdown()
```

### Concurrent Transcription

```python
from app.infrastructure.stt import StreamingTranscriber, SpeechRecognitionService

# Initialize
service = SpeechRecognitionService()
transcriber = StreamingTranscriber(service=service, worker_count=4)
await transcriber.start()

# Queue segments (non-blocking)
for segment in segments:
    await transcriber.transcribe(segment, wait_result=False)

# Or wait for result
result = await transcriber.transcribe(segment, wait_result=True)
print(f"Result: {result.transcript.text}")

# Check status
status = transcriber.get_queue_status()
print(f"Queue size: {status['queue_size']}")
print(f"Processed: {status['stats']['processed']}")

# Cleanup
await transcriber.stop()
```

### Metrics

```python
from app.infrastructure.stt import get_metrics_collector

metrics = get_metrics_collector()

# Per-stream metrics
stream_metrics = await metrics.get_stream_metrics("stream_123")
print(f"P95 Latency: {stream_metrics['latency']['p95_ms']:.0f}ms")
print(f"Avg Confidence: {stream_metrics['confidence']['avg']:.2%}")
print(f"Success Rate: {stream_metrics['successful_recognitions']}/{stream_metrics['total_recognitions']}")

# Aggregate metrics
agg = await metrics.get_aggregate_metrics()
print(f"Active streams: {agg['active_streams']}")
print(f"Overall success rate: {agg['successful_rate']:.1%}")
```

### Performance Monitoring

```python
from app.infrastructure.stt import get_performance_monitor

monitor = get_performance_monitor()

# Record latencies
await monitor.record_latency(285.0)

# Check memory
memory_ok = await monitor.check_memory()

# Get performance report
report = await monitor.get_performance_report(active_streams=5)
print(f"Latency: {report.latency_ms:.0f}ms")
print(f"Memory: {report.memory_mb:.0f}MB")
print(f"Meets targets: {report.meets_latency_target and report.meets_memory_target}")

# Get percentiles
percentiles = await monitor.get_latency_percentiles()
print(f"P50: {percentiles['p50']:.0f}ms, P95: {percentiles['p95']:.0f}ms, P99: {percentiles['p99']:.0f}ms")
```

## Language Detection

```python
# Auto-detect (default)
result = await service.recognize(segment)
print(f"Detected: {result.transcript.language}")

# Override language
result = await service.recognize(segment, language_override="te")  # Telugu

# Supported languages
# en - English
# te - Telugu
# hi - Hindi
# auto - Automatic detection
```

## Error Handling

```python
from app.infrastructure.stt import TranscriptionError

try:
    result = await service.recognize(segment)
    if not result.success:
        error = result.error
        print(f"Code: {error.error_code}")
        print(f"Message: {error.error_message}")
        
        if error.is_retryable:
            # Retry logic here
            pass
except TranscriptionError as e:
    print(f"STT Error: {e}")
except Exception as e:
    print(f"Unexpected error: {e}")
```

## Configuration Management

```python
from app.infrastructure.stt import STTConfig, get_stt_config, set_stt_config

# Get current config
config = get_stt_config()

# Or create custom config
config = STTConfig(
    model="small",
    device="cuda",
    compute_type="float16",
    cpu_threads=8,
    confidence_threshold=0.6,
    worker_threads=4,
)

# Validate
if config.validate():
    set_stt_config(config)
    print("Config applied")
```

## Event Integration

```python
from app.infrastructure.stt import STTEventBus

# Initialize with Phase 6 event bus
event_bus = STTEventBus(phase_6_event_bus)

# Publish events
await event_bus.publish_recognition_started(
    stream_id="stream_123",
    session_id="session_456",
    segment_id="seg_001",
)

await event_bus.publish_transcript_ready(
    stream_id="stream_123",
    session_id="session_456",
    segment_id="seg_001",
    transcript_id="transcript_789",
    text="Hello world",
    language="en",
    confidence=0.92,
    word_count=2,
    processing_time_ms=285.0,
)
```

## Testing

```bash
# Run all tests
pytest backend/tests/test_stt.py -v

# Run with coverage
pytest backend/tests/test_stt.py -v --cov=app/infrastructure/stt --cov-report=html

# Run specific test
pytest backend/tests/test_stt.py::TestNormalizer::test_remove_filler_words -v
```

## Performance Tuning

### For Speed (Priority: Latency)

```python
config = STTConfig(
    model="tiny",                    # Smallest model
    device="cuda",                   # GPU acceleration
    compute_type="int8",             # Fastest computation
    cpu_threads=8,                   # More CPU threads
    beam_size=3,                     # Faster beam search
    worker_threads=4,                # Concurrent workers
)
```

### For Accuracy (Priority: Quality)

```python
config = STTConfig(
    model="large-v3",                # Largest model
    device="cuda",                   # GPU if available
    compute_type="float16",          # More precision
    cpu_threads=8,
    beam_size=10,                    # Slower but more accurate
    confidence_threshold=0.7,        # Higher threshold
)
```

### For Efficiency (Priority: Balance)

```python
config = STTConfig(
    model="small",                   # Balanced size
    device="cpu",                    # CPU only
    compute_type="int8",
    cpu_threads=4,
    beam_size=5,
    worker_threads=4,
)
```

## Troubleshooting

### High Latency

```python
# Reduce latency
config.model = "tiny"              # Use smaller model
config.cpu_threads = 8             # Use more threads
config.beam_size = 3               # Reduce beam search
config.device = "cuda"             # Use GPU
```

### Memory Issues

```python
# Reduce memory
config.model = "tiny"              # Smaller model uses less memory
config.worker_threads = 2          # Fewer workers
queue_size = 500                   # Smaller queue
```

### Low Confidence

```python
# Improve confidence scores
config.beam_size = 10              # Better search
config.temperature = 0.5           # More variance
# Also check audio quality from Phase 8 VAD
```

## Model Files

Models are automatically downloaded on first use:

```
~/.cache/huggingface/hub/
├── faster-whisper-tiny/
├── faster-whisper-base/
├── faster-whisper-small/
├── faster-whisper-medium/
└── faster-whisper-large-v3/
```

### Model Sizes

| Model | Size | Speed | Accuracy | Memory |
|-------|------|-------|----------|--------|
| tiny | 39M | ⚡⚡⚡ | ⭐ | ~140MB |
| base | 74M | ⚡⚡ | ⭐⭐ | ~290MB |
| small | 244M | ⚡ | ⭐⭐⭐ | ~465MB |
| medium | 769M | ⚪ | ⭐⭐⭐⭐ | ~1.4GB |
| large-v3 | 2.9GB | 🐢 | ⭐⭐⭐⭐⭐ | ~2.9GB |

## Development Workflow

### 1. Initialize Service

```python
# In your FastAPI startup
from app.infrastructure.stt import SpeechRecognitionService

service = SpeechRecognitionService()
await service.initialize()
```

### 2. Process Segments

```python
# Receive from Phase 8 VAD
segment = receive_from_vad()

# Recognize
result = await service.recognize(segment)

# Handle result
if result.success:
    publish_event("transcript_ready", result.transcript)
else:
    publish_event("recognition_failed", result.error)
```

### 3. Monitor Performance

```python
# Get metrics periodically
metrics = get_metrics_collector()
stats = await metrics.get_aggregate_metrics()

if stats["average_latency_ms"] > 400:
    log_warning("Latency degradation detected")
```

### 4. Cleanup

```python
# On shutdown
await service.shutdown()
```

## API Reference

### Main Classes

```python
# Configuration
from app.infrastructure.stt import STTConfig, get_stt_config

# Models
from app.infrastructure.stt import Transcript, TranscriptMetadata

# Services
from app.infrastructure.stt import SpeechRecognitionService
from app.infrastructure.stt import StreamingTranscriber

# Processing
from app.infrastructure.stt import TranscriptNormalizer
from app.infrastructure.stt import TranscriptValidator

# Monitoring
from app.infrastructure.stt import get_metrics_collector
from app.infrastructure.stt import get_performance_monitor

# Events
from app.infrastructure.stt import STTEventBus
from app.infrastructure.stt import TranscriptReadyEvent
```

## See Also

- `PHASE_9_COMPLETE.md` - Full documentation
- `PHASE_9_IMPLEMENTATION_SUMMARY.md` - Implementation details
- Phase 8: Voice Activity Detection (input)
- Phase 10: LLM Layer (output consumer)

---

**Phase 9 is production-ready. Happy transcribing! 🎤**
