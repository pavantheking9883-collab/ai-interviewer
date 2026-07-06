"""
Advanced Metrics Engine

Comprehensive metrics collection for enterprise monitoring:
  - TTFB (Time to First Byte)
  - Chunk latency and jitter
  - Packet loss tracking
  - Audio quality metrics
  - Feature usage (emotion, persona, language)
  - Performance percentiles (P50, P95, P99)
  - Real-time and aggregate statistics
"""

from __future__ import annotations

import logging
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class MetricSample:
    """Single metric sample."""
    
    timestamp: float = field(default_factory=time.time)
    value: float = 0.0
    tags: dict = field(default_factory=dict)


class AdvancedMetricsEngine:
    """
    Enterprise-grade metrics collection and analysis.
    """
    
    def __init__(self, window_size: int = 10000):
        """
        Initialize metrics engine.
        
        Args:
            window_size: Size of rolling window for percentile calculations
        """
        self.window_size = window_size
        
        # Metric streams (rolling windows)
        self._ttfb_samples: deque = deque(maxlen=window_size)
        self._chunk_latency_samples: deque = deque(maxlen=window_size)
        self._jitter_samples: deque = deque(maxlen=window_size)
        self._packet_loss_samples: deque = deque(maxlen=window_size)
        
        # Feature usage tracking
        self._emotion_usage: dict[str, int] = defaultdict(int)
        self._persona_usage: dict[str, int] = defaultdict(int)
        self._language_usage: dict[str, int] = defaultdict(int)
        self._codec_usage: dict[str, int] = defaultdict(int)
        
        # Aggregated stats
        self._total_streams = 0
        self._total_errors = 0
        self._total_interruptions = 0
        
        logger.info("AdvancedMetricsEngine initialized")
    
    def record_ttfb(self, ttfb_ms: float, tags: Optional[dict] = None) -> None:
        """Record Time to First Byte metric."""
        sample = MetricSample(value=ttfb_ms, tags=tags or {})
        self._ttfb_samples.append(sample)
        
        if ttfb_ms > 150:
            logger.warning(f"TTFB exceeded SLA: {ttfb_ms:.1f}ms > 150ms")
    
    def record_chunk_latency(
        self,
        latency_ms: float,
        tags: Optional[dict] = None,
    ) -> None:
        """Record chunk delivery latency."""
        sample = MetricSample(value=latency_ms, tags=tags or {})
        self._chunk_latency_samples.append(sample)
        
        if latency_ms > 15:
            logger.warning(f"Chunk latency exceeded SLA: {latency_ms:.1f}ms > 15ms")
    
    def record_jitter(self, jitter_ms: float, tags: Optional[dict] = None) -> None:
        """Record jitter (latency variance)."""
        sample = MetricSample(value=jitter_ms, tags=tags or {})
        self._jitter_samples.append(sample)
    
    def record_packet_loss(
        self,
        loss_percent: float,
        tags: Optional[dict] = None,
    ) -> None:
        """Record packet loss percentage."""
        sample = MetricSample(value=loss_percent, tags=tags or {})
        self._packet_loss_samples.append(sample)
    
    def record_emotion(self, emotion: str) -> None:
        """Track emotion usage."""
        self._emotion_usage[emotion] += 1
    
    def record_persona(self, persona: str) -> None:
        """Track persona usage."""
        self._persona_usage[persona] += 1
    
    def record_language(self, language: str) -> None:
        """Track language usage."""
        self._language_usage[language] += 1
    
    def record_codec(self, codec: str) -> None:
        """Track codec usage."""
        self._codec_usage[codec] += 1
    
    def record_stream(self) -> None:
        """Track stream creation."""
        self._total_streams += 1
    
    def record_error(self) -> None:
        """Track error occurrence."""
        self._total_errors += 1
    
    def record_interruption(self) -> None:
        """Track interruption occurrence."""
        self._total_interruptions += 1
    
    def _calculate_percentile(
        self,
        samples: deque,
        percentile: float,
    ) -> Optional[float]:
        """
        Calculate percentile from samples.
        
        Args:
            samples: Deque of metric samples
            percentile: Percentile to calculate (0-100)
        
        Returns:
            Percentile value or None if insufficient samples
        """
        if not samples:
            return None
        
        sorted_values = sorted([s.value for s in samples])
        index = int(len(sorted_values) * (percentile / 100))
        index = min(index, len(sorted_values) - 1)
        
        return sorted_values[index]
    
    def get_ttfb_stats(self) -> dict:
        """Get TTFB statistics."""
        if not self._ttfb_samples:
            return {}
        
        values = [s.value for s in self._ttfb_samples]
        
        return {
            "samples": len(values),
            "avg_ms": sum(values) / len(values),
            "min_ms": min(values),
            "max_ms": max(values),
            "p50_ms": self._calculate_percentile(self._ttfb_samples, 50),
            "p95_ms": self._calculate_percentile(self._ttfb_samples, 95),
            "p99_ms": self._calculate_percentile(self._ttfb_samples, 99),
            "sla_compliant": all(v < 150 for v in values),
        }
    
    def get_chunk_latency_stats(self) -> dict:
        """Get chunk latency statistics."""
        if not self._chunk_latency_samples:
            return {}
        
        values = [s.value for s in self._chunk_latency_samples]
        
        return {
            "samples": len(values),
            "avg_ms": sum(values) / len(values),
            "min_ms": min(values),
            "max_ms": max(values),
            "p50_ms": self._calculate_percentile(self._chunk_latency_samples, 50),
            "p95_ms": self._calculate_percentile(self._chunk_latency_samples, 95),
            "p99_ms": self._calculate_percentile(self._chunk_latency_samples, 99),
            "sla_compliant": all(v < 15 for v in values),
        }
    
    def get_jitter_stats(self) -> dict:
        """Get jitter statistics."""
        if not self._jitter_samples:
            return {}
        
        values = [s.value for s in self._jitter_samples]
        
        return {
            "samples": len(values),
            "avg_ms": sum(values) / len(values),
            "max_ms": max(values),
            "p95_ms": self._calculate_percentile(self._jitter_samples, 95),
        }
    
    def get_packet_loss_stats(self) -> dict:
        """Get packet loss statistics."""
        if not self._packet_loss_samples:
            return {}
        
        values = [s.value for s in self._packet_loss_samples]
        
        return {
            "samples": len(values),
            "avg_percent": sum(values) / len(values),
            "max_percent": max(values),
            "loss_rate": (sum(1 for v in values if v > 0) / len(values)) * 100,
        }
    
    def get_feature_usage(self) -> dict:
        """Get feature usage statistics."""
        return {
            "emotions": dict(self._emotion_usage),
            "personas": dict(self._persona_usage),
            "languages": dict(self._language_usage),
            "codecs": dict(self._codec_usage),
        }
    
    def get_aggregate_stats(self) -> dict:
        """Get aggregate statistics."""
        error_rate = (
            (self._total_errors / self._total_streams * 100)
            if self._total_streams > 0 else 0
        )
        
        return {
            "total_streams": self._total_streams,
            "total_errors": self._total_errors,
            "error_rate_percent": error_rate,
            "total_interruptions": self._total_interruptions,
            "interruption_rate": (
                (self._total_interruptions / self._total_streams * 100)
                if self._total_streams > 0 else 0
            ),
        }
    
    def get_comprehensive_report(self) -> dict:
        """Get comprehensive metrics report."""
        return {
            "timestamp": time.time(),
            "ttfb": self.get_ttfb_stats(),
            "chunk_latency": self.get_chunk_latency_stats(),
            "jitter": self.get_jitter_stats(),
            "packet_loss": self.get_packet_loss_stats(),
            "feature_usage": self.get_feature_usage(),
            "aggregate": self.get_aggregate_stats(),
        }
    
    def reset(self) -> None:
        """Reset all metrics."""
        self._ttfb_samples.clear()
        self._chunk_latency_samples.clear()
        self._jitter_samples.clear()
        self._packet_loss_samples.clear()
        self._emotion_usage.clear()
        self._persona_usage.clear()
        self._language_usage.clear()
        self._codec_usage.clear()
        self._total_streams = 0
        self._total_errors = 0
        self._total_interruptions = 0
        
        logger.info("Metrics reset")


# Global metrics engine singleton
_advanced_metrics_engine: Optional[AdvancedMetricsEngine] = None


def get_advanced_metrics_engine() -> AdvancedMetricsEngine:
    """Get global advanced metrics engine singleton."""
    global _advanced_metrics_engine
    if _advanced_metrics_engine is None:
        _advanced_metrics_engine = AdvancedMetricsEngine()
    return _advanced_metrics_engine
