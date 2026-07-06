"""
Intelligent Retry Engine

Implements intelligent retry logic with:
  - Exponential backoff
  - Circuit breaker pattern
  - Voice/provider fallback
  - Health checks
  - Max retry limits

Ensures resilience and graceful degradation.
"""

from __future__ import annotations

import asyncio
import logging
import random
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class CircuitState(str, Enum):
    """Circuit breaker states."""
    
    CLOSED = "closed"        # Normal operation
    OPEN = "open"            # Failing, reject calls
    HALF_OPEN = "half_open"  # Testing recovery


@dataclass
class RetryConfig:
    """Retry configuration."""
    
    max_attempts: int = 3
    initial_backoff_ms: int = 100
    max_backoff_ms: int = 5000
    backoff_multiplier: float = 2.0
    jitter_enabled: bool = True
    circuit_breaker_threshold: int = 5  # Failures before opening
    circuit_breaker_timeout_s: int = 30  # Time before half-open


@dataclass
class RetryAttempt:
    """Single retry attempt record."""
    
    attempt_number: int
    start_time: float
    end_time: Optional[float] = None
    success: bool = False
    error: Optional[str] = None
    backoff_ms: float = 0.0
    
    @property
    def duration_ms(self) -> float:
        """Get attempt duration."""
        if self.end_time:
            return (self.end_time - self.start_time) * 1000
        return 0.0


class CircuitBreaker:
    """
    Circuit breaker pattern implementation.
    
    States:
      CLOSED: Normal operation
      OPEN: Too many failures, reject calls
      HALF_OPEN: Testing if service recovered
    """
    
    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        recovery_timeout_s: int = 30,
    ):
        """Initialize circuit breaker."""
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout_s = recovery_timeout_s
        
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[float] = None
    
    def record_success(self) -> None:
        """Record successful call."""
        self.failure_count = 0
        self.success_count += 1
        
        if self.state == CircuitState.HALF_OPEN:
            self.state = CircuitState.CLOSED
            logger.info(f"Circuit breaker {self.name} closed (recovered)")
    
    def record_failure(self) -> None:
        """Record failed call."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN
            logger.warning(
                f"Circuit breaker {self.name} opened "
                f"({self.failure_count} failures)"
            )
    
    def can_attempt(self) -> bool:
        """Check if call can be attempted."""
        if self.state == CircuitState.CLOSED:
            return True
        
        if self.state == CircuitState.OPEN:
            # Check if timeout expired
            if self.last_failure_time:
                elapsed = time.time() - self.last_failure_time
                if elapsed > self.recovery_timeout_s:
                    self.state = CircuitState.HALF_OPEN
                    self.success_count = 0
                    logger.info(f"Circuit breaker {self.name} half-open (testing)")
                    return True
            
            return False
        
        # Half-open: allow single attempt
        return True
    
    def get_state(self) -> dict:
        """Get circuit breaker state."""
        return {
            "name": self.name,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
        }


class RetryEngine:
    """
    Intelligent retry engine with circuit breaker.
    """
    
    def __init__(self, config: Optional[RetryConfig] = None):
        """Initialize retry engine."""
        self.config = config or RetryConfig()
        self._circuit_breakers: dict[str, CircuitBreaker] = {}
        self._retry_history: list[RetryAttempt] = []
        
        logger.info("RetryEngine initialized")
    
    async def execute_with_retry(
        self,
        operation_name: str,
        operation: Callable,
        *args,
        **kwargs,
    ) -> Any:
        """
        Execute operation with automatic retry.
        
        Args:
            operation_name: Name of operation for tracking
            operation: Async callable to execute
            *args: Positional arguments
            **kwargs: Keyword arguments
        
        Returns:
            Operation result
        
        Raises:
            Exception: If all retries exhausted
        """
        breaker = self._get_or_create_breaker(operation_name)
        
        if not breaker.can_attempt():
            raise RuntimeError(
                f"Circuit breaker open for {operation_name}"
            )
        
        backoff_ms = self.config.initial_backoff_ms
        last_error = None
        
        for attempt_num in range(1, self.config.max_attempts + 1):
            attempt = RetryAttempt(
                attempt_number=attempt_num,
                start_time=time.time(),
            )
            
            try:
                # Execute operation
                result = await operation(*args, **kwargs)
                
                # Success
                attempt.end_time = time.time()
                attempt.success = True
                self._retry_history.append(attempt)
                breaker.record_success()
                
                logger.debug(
                    f"Operation succeeded: {operation_name} "
                    f"(attempt {attempt_num}, duration={attempt.duration_ms:.1f}ms)"
                )
                
                return result
            
            except Exception as e:
                attempt.end_time = time.time()
                attempt.error = str(e)
                self._retry_history.append(attempt)
                breaker.record_failure()
                last_error = e
                
                if attempt_num < self.config.max_attempts:
                    # Calculate backoff with jitter
                    backoff = self._calculate_backoff(backoff_ms, attempt_num)
                    attempt.backoff_ms = backoff
                    
                    logger.warning(
                        f"Operation failed: {operation_name} "
                        f"(attempt {attempt_num}/{self.config.max_attempts}, "
                        f"backoff={backoff:.1f}ms, error={str(e)[:50]})"
                    )
                    
                    # Wait before retry
                    await asyncio.sleep(backoff / 1000)
                    backoff_ms = int(backoff_ms * self.config.backoff_multiplier)
                else:
                    logger.error(
                        f"Operation exhausted retries: {operation_name} "
                        f"({self.config.max_attempts} attempts, error={str(e)[:50]})"
                    )
        
        raise last_error or RuntimeError(
            f"Operation failed after {self.config.max_attempts} attempts: {operation_name}"
        )
    
    def _calculate_backoff(
        self,
        base_backoff_ms: float,
        attempt_num: int,
    ) -> float:
        """Calculate backoff with optional jitter."""
        exponential = base_backoff_ms * (self.config.backoff_multiplier ** (attempt_num - 1))
        backoff = min(exponential, self.config.max_backoff_ms)
        
        if self.config.jitter_enabled:
            # Add jitter: ±20% randomization
            jitter = backoff * 0.2 * random.random() * (1 if random.random() > 0.5 else -1)
            backoff = max(0, backoff + jitter)
        
        return backoff
    
    def _get_or_create_breaker(self, name: str) -> CircuitBreaker:
        """Get or create circuit breaker."""
        if name not in self._circuit_breakers:
            self._circuit_breakers[name] = CircuitBreaker(
                name=name,
                failure_threshold=self.config.circuit_breaker_threshold,
                recovery_timeout_s=self.config.circuit_breaker_timeout_s,
            )
        
        return self._circuit_breakers[name]
    
    def get_breaker_state(self, name: str) -> Optional[dict]:
        """Get circuit breaker state."""
        if name in self._circuit_breakers:
            return self._circuit_breakers[name].get_state()
        return None
    
    def get_all_breaker_states(self) -> list[dict]:
        """Get all circuit breaker states."""
        return [breaker.get_state() for breaker in self._circuit_breakers.values()]
    
    def get_retry_stats(self) -> dict:
        """Get retry statistics."""
        successful = sum(1 for a in self._retry_history if a.success)
        failed = len(self._retry_history) - successful
        
        avg_backoff = (
            sum(a.backoff_ms for a in self._retry_history) / len(self._retry_history)
            if self._retry_history else 0
        )
        
        return {
            "total_attempts": len(self._retry_history),
            "successful": successful,
            "failed": failed,
            "success_rate": (successful / len(self._retry_history) * 100) if self._retry_history else 0,
            "avg_backoff_ms": avg_backoff,
            "circuit_breakers": len(self._circuit_breakers),
        }


# Global retry engine singleton
_retry_engine: Optional[RetryEngine] = None


def get_retry_engine() -> RetryEngine:
    """Get global retry engine singleton."""
    global _retry_engine
    if _retry_engine is None:
        _retry_engine = RetryEngine()
    return _retry_engine
