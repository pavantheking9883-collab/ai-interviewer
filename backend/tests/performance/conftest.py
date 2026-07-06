"""
Performance test fixtures and utilities.

These tests validate that each component meets its performance budget.
They are marked @pytest.mark.performance and run separately from unit tests.

Run with:
    pytest tests/performance/ -v -m performance
"""
from __future__ import annotations

import statistics
import time
from typing import Callable, List

import pytest


class LatencyRecorder:
    """Record and analyze latency measurements."""

    def __init__(self, name: str, budget_ms: float):
        self.name = name
        self.budget_ms = budget_ms
        self.measurements: List[float] = []

    def record(self, duration_ms: float) -> None:
        self.measurements.append(duration_ms)

    def p50(self) -> float:
        return statistics.median(self.measurements)

    def p95(self) -> float:
        if len(self.measurements) < 20:
            return max(self.measurements)
        sorted_m = sorted(self.measurements)
        idx = int(len(sorted_m) * 0.95)
        return sorted_m[idx]

    def p99(self) -> float:
        if len(self.measurements) < 100:
            return max(self.measurements)
        sorted_m = sorted(self.measurements)
        idx = int(len(sorted_m) * 0.99)
        return sorted_m[idx]

    def assert_p95_within_budget(self) -> None:
        """Assert P95 latency is within the defined budget."""
        p95 = self.p95()
        assert p95 <= self.budget_ms, (
            f"{self.name}: P95 latency {p95:.1f}ms exceeds budget {self.budget_ms}ms\n"
            f"  Measurements: min={min(self.measurements):.1f}ms, "
            f"p50={self.p50():.1f}ms, p95={p95:.1f}ms, "
            f"max={max(self.measurements):.1f}ms"
        )

    def report(self) -> str:
        if not self.measurements:
            return f"{self.name}: no measurements"
        return (
            f"{self.name} (budget: ≤{self.budget_ms}ms)\n"
            f"  samples={len(self.measurements)}, "
            f"min={min(self.measurements):.1f}ms, "
            f"p50={self.p50():.1f}ms, "
            f"p95={self.p95():.1f}ms, "
            f"max={max(self.measurements):.1f}ms\n"
            f"  status: {'✅ PASS' if self.p95() <= self.budget_ms else '❌ FAIL'}"
        )


@pytest.fixture
def latency_recorder():
    """Factory fixture for creating LatencyRecorder instances."""
    def _make(name: str, budget_ms: float) -> LatencyRecorder:
        return LatencyRecorder(name, budget_ms)
    return _make


def measure_ms(fn: Callable, *args, **kwargs) -> float:
    """Measure execution time of a synchronous function in milliseconds."""
    start = time.perf_counter()
    fn(*args, **kwargs)
    return (time.perf_counter() - start) * 1000


async def measure_async_ms(fn: Callable, *args, **kwargs) -> float:
    """Measure execution time of an async function in milliseconds."""
    start = time.perf_counter()
    await fn(*args, **kwargs)
    return (time.perf_counter() - start) * 1000


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "performance: performance budget validation tests"
    )
