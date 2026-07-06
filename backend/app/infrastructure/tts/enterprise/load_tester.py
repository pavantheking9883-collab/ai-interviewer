"""
Load Testing Framework

Supports stress testing at scale:
  - 100 concurrent interviews
  - 500 concurrent interviews
  - 1000 concurrent interviews
  - 5000 concurrent interviews

Provides comprehensive benchmark reports.
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

logger = logging.getLogger(__name__)


@dataclass
class LoadTestResult:
    """Single load test execution result."""
    
    request_id: str
    start_time: float
    end_time: Optional[float] = None
    success: bool = False
    error: Optional[str] = None
    ttfb_ms: float = 0.0
    total_duration_ms: float = 0.0
    
    @property
    def duration_ms(self) -> float:
        """Get execution duration."""
        if self.end_time:
            return (self.end_time - self.start_time) * 1000
        return 0.0


@dataclass
class LoadTestReport:
    """Comprehensive load test report."""
    
    test_name: str
    concurrent_users: int
    duration_seconds: float
    
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    
    results: list[LoadTestResult] = field(default_factory=list)
    
    @property
    def success_rate(self) -> float:
        """Get success rate percentage."""
        if self.total_requests == 0:
            return 0.0
        return (self.successful_requests / self.total_requests) * 100
    
    @property
    def avg_ttfb_ms(self) -> float:
        """Get average TTFB."""
        successful = [r for r in self.results if r.success]
        if not successful:
            return 0.0
        return sum(r.ttfb_ms for r in successful) / len(successful)
    
    @property
    def avg_duration_ms(self) -> float:
        """Get average duration."""
        successful = [r for r in self.results if r.success]
        if not successful:
            return 0.0
        return sum(r.total_duration_ms for r in successful) / len(successful)
    
    @property
    def min_ttfb_ms(self) -> float:
        """Get minimum TTFB."""
        successful = [r for r in self.results if r.success]
        return min((r.ttfb_ms for r in successful), default=0.0)
    
    @property
    def max_ttfb_ms(self) -> float:
        """Get maximum TTFB."""
        successful = [r for r in self.results if r.success]
        return max((r.ttfb_ms for r in successful), default=0.0)
    
    def get_percentile_ttfb(self, percentile: float) -> float:
        """Get TTFB percentile."""
        successful = [r for r in self.results if r.success]
        if not successful:
            return 0.0
        
        sorted_ttfbs = sorted(r.ttfb_ms for r in successful)
        index = int(len(sorted_ttfbs) * (percentile / 100))
        index = min(index, len(sorted_ttfbs) - 1)
        
        return sorted_ttfbs[index]
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "test_name": self.test_name,
            "concurrent_users": self.concurrent_users,
            "duration_seconds": self.duration_seconds,
            "total_requests": self.total_requests,
            "successful_requests": self.successful_requests,
            "failed_requests": self.failed_requests,
            "success_rate_percent": self.success_rate,
            "avg_ttfb_ms": self.avg_ttfb_ms,
            "avg_duration_ms": self.avg_duration_ms,
            "min_ttfb_ms": self.min_ttfb_ms,
            "max_ttfb_ms": self.max_ttfb_ms,
            "p50_ttfb_ms": self.get_percentile_ttfb(50),
            "p95_ttfb_ms": self.get_percentile_ttfb(95),
            "p99_ttfb_ms": self.get_percentile_ttfb(99),
            "throughput_rps": self.total_requests / self.duration_seconds if self.duration_seconds > 0 else 0,
        }


class LoadTester:
    """
    Enterprise load testing framework.
    """
    
    def __init__(self):
        """Initialize load tester."""
        logger.info("LoadTester initialized")
    
    async def run_test(
        self,
        test_name: str,
        concurrent_users: int,
        operation: Callable,
        duration_seconds: float = 60,
        operation_args: Optional[dict] = None,
    ) -> LoadTestReport:
        """
        Run load test with specified concurrency.
        
        Args:
            test_name: Name of test
            concurrent_users: Number of concurrent users
            operation: Async callable to execute for each user
            duration_seconds: Test duration
            operation_args: Arguments to pass to operation
        
        Returns:
            LoadTestReport with results
        """
        operation_args = operation_args or {}
        report = LoadTestReport(
            test_name=test_name,
            concurrent_users=concurrent_users,
            duration_seconds=duration_seconds,
        )
        
        logger.info(
            f"Starting load test: {test_name} "
            f"({concurrent_users} concurrent users, {duration_seconds}s)"
        )
        
        test_start = time.time()
        semaphore = asyncio.Semaphore(concurrent_users)
        tasks = []
        
        async def rate_limited_operation(request_id: str) -> LoadTestResult:
            """Execute operation with rate limiting."""
            async with semaphore:
                result = LoadTestResult(
                    request_id=request_id,
                    start_time=time.time(),
                )
                
                try:
                    # Execute operation
                    ttfb = await operation(**operation_args)
                    
                    result.ttfb_ms = ttfb if ttfb else 0.0
                    result.end_time = time.time()
                    result.total_duration_ms = result.duration_ms
                    result.success = True
                    
                except Exception as e:
                    result.error = str(e)
                    result.end_time = time.time()
                    result.success = False
                    logger.error(f"Operation failed: {e}")
                
                return result
        
        # Generate requests until duration expires
        request_count = 0
        while time.time() - test_start < duration_seconds:
            request_id = f"req-{request_count}"
            task = rate_limited_operation(request_id)
            tasks.append(task)
            request_count += 1
            
            # Small delay to distribute requests
            await asyncio.sleep(0.01)
        
        # Execute all tasks
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Task failed: {result}")
                continue
            
            report.results.append(result)
            report.total_requests += 1
            
            if result.success:
                report.successful_requests += 1
            else:
                report.failed_requests += 1
        
        logger.info(
            f"Load test completed: {test_name}, "
            f"requests={report.total_requests}, "
            f"success={report.successful_requests}, "
            f"success_rate={report.success_rate:.1f}%"
        )
        
        return report
    
    async def run_benchmark_suite(
        self,
        operation: Callable,
        operation_args: Optional[dict] = None,
    ) -> dict:
        """
        Run complete benchmark suite at different scales.
        
        Args:
            operation: Async callable to benchmark
            operation_args: Operation arguments
        
        Returns:
            Dictionary of reports for each scale
        """
        scales = [100, 500, 1000, 5000]
        reports = {}
        
        logger.info("Starting benchmark suite")
        
        for scale in scales:
            report = await self.run_test(
                test_name=f"benchmark_{scale}_concurrent",
                concurrent_users=scale,
                operation=operation,
                duration_seconds=30,
                operation_args=operation_args,
            )
            
            reports[f"{scale}_concurrent"] = report.to_dict()
            
            # Cool down between tests
            await asyncio.sleep(5)
        
        logger.info("Benchmark suite completed")
        
        return reports
    
    def generate_report_markdown(self, report: LoadTestReport) -> str:
        """
        Generate markdown report.
        
        Args:
            report: LoadTestReport
        
        Returns:
            Markdown formatted report
        """
        md = f"""# Load Test Report: {report.test_name}

## Summary
- **Concurrent Users**: {report.concurrent_users}
- **Duration**: {report.duration_seconds}s
- **Total Requests**: {report.total_requests}
- **Successful**: {report.successful_requests}
- **Failed**: {report.failed_requests}
- **Success Rate**: {report.success_rate:.1f}%

## Performance Metrics
- **Throughput**: {report.total_requests / report.duration_seconds:.2f} req/s
- **Avg TTFB**: {report.avg_ttfb_ms:.1f}ms
- **Min TTFB**: {report.min_ttfb_ms:.1f}ms
- **Max TTFB**: {report.max_ttfb_ms:.1f}ms
- **P50 TTFB**: {report.get_percentile_ttfb(50):.1f}ms
- **P95 TTFB**: {report.get_percentile_ttfb(95):.1f}ms
- **P99 TTFB**: {report.get_percentile_ttfb(99):.1f}ms
- **Avg Duration**: {report.avg_duration_ms:.1f}ms

## SLA Compliance
- **TTFB < 150ms**: {'✓' if report.avg_ttfb_ms < 150 else '✗'}
- **Success Rate > 99%**: {'✓' if report.success_rate > 99 else '✗'}
"""
        
        return md


# Global load tester singleton
_load_tester: Optional[LoadTester] = None


def get_load_tester() -> LoadTester:
    """Get global load tester singleton."""
    global _load_tester
    if _load_tester is None:
        _load_tester = LoadTester()
    return _load_tester
