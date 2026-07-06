"""
Metrics Collection - Component 11

Tracks LLM interaction metrics for monitoring and optimization.
"""

import logging
import time
from dataclasses import dataclass, field
from collections import deque
from typing import Dict, Optional

logger = logging.getLogger(__name__)


@dataclass
class LLMMetrics:
    """Metrics for LLM interactions."""

    provider: str
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0

    # Latency
    latencies: deque = field(default_factory=lambda: deque(maxlen=1000))
    avg_latency_ms: float = 0.0
    p50_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0
    p99_latency_ms: float = 0.0

    # Tokens
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    avg_input_tokens: float = 0.0
    avg_output_tokens: float = 0.0

    # Cost (rough estimate)
    estimated_cost: float = 0.0

    def update_latency(self, latency_ms: float) -> None:
        """Update latency metrics."""
        self.latencies.append(latency_ms)
        if self.latencies:
            sorted_lat = sorted(self.latencies)
            n = len(sorted_lat)
            self.avg_latency_ms = sum(sorted_lat) / n
            self.p50_latency_ms = sorted_lat[n // 2]
            self.p95_latency_ms = sorted_lat[int(n * 0.95)]
            self.p99_latency_ms = sorted_lat[int(n * 0.99)]

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "provider": self.provider,
            "total_requests": self.total_requests,
            "successful": self.successful_requests,
            "failed": self.failed_requests,
            "latency": {
                "avg_ms": self.avg_latency_ms,
                "p50_ms": self.p50_latency_ms,
                "p95_ms": self.p95_latency_ms,
                "p99_ms": self.p99_latency_ms,
            },
            "tokens": {
                "total_input": self.total_input_tokens,
                "total_output": self.total_output_tokens,
                "avg_input": self.avg_input_tokens,
                "avg_output": self.avg_output_tokens,
            },
        }


class LLMMetricsCollector:
    """Collects LLM metrics."""

    def __init__(self):
        """Initialize collector."""
        self._metrics: Dict[str, LLMMetrics] = {}

    async def get_or_create_metrics(self, provider: str) -> LLMMetrics:
        """Get or create metrics for provider."""
        if provider not in self._metrics:
            self._metrics[provider] = LLMMetrics(provider=provider)
        return self._metrics[provider]

    async def record_llm_request(
        self,
        provider: str,
        latency_ms: float,
        input_tokens: int = 0,
        output_tokens: int = 0,
        success: bool = True,
    ) -> None:
        """Record LLM request."""
        metrics = await self.get_or_create_metrics(provider)

        metrics.total_requests += 1
        if success:
            metrics.successful_requests += 1
        else:
            metrics.failed_requests += 1

        metrics.update_latency(latency_ms)
        metrics.total_input_tokens += input_tokens
        metrics.total_output_tokens += output_tokens

        # Estimate cost (rough)
        # Gemini: $0.075/M input, $0.30/M output
        metrics.estimated_cost += (input_tokens * 0.075 + output_tokens * 0.30) / 1000000

    async def get_provider_metrics(self, provider: str) -> dict:
        """Get metrics for a provider."""
        metrics = await self.get_or_create_metrics(provider)
        return metrics.to_dict()

    async def get_aggregate_metrics(self) -> dict:
        """Get aggregated metrics."""
        total_requests = sum(m.total_requests for m in self._metrics.values())
        total_successful = sum(m.successful_requests for m in self._metrics.values())

        all_latencies = []
        for metrics in self._metrics.values():
            all_latencies.extend(metrics.latencies)

        avg_latency = sum(all_latencies) / len(all_latencies) if all_latencies else 0

        return {
            "total_requests": total_requests,
            "success_rate": (total_successful / total_requests * 100) if total_requests > 0 else 0,
            "average_latency_ms": avg_latency,
            "providers": {provider: metrics.to_dict() for provider, metrics in self._metrics.items()},
        }


# Global metrics collector
_metrics_collector: Optional[LLMMetricsCollector] = None


def get_metrics_collector() -> LLMMetricsCollector:
    """Get global metrics collector."""
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = LLMMetricsCollector()
    return _metrics_collector
