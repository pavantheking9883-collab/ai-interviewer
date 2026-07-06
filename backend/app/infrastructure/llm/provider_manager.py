"""
Provider Manager - Singleton

Manages multiple LLM providers with connection pooling, failover, rate limiting,
circuit breaker, and automatic health checks.

Strategy:
1. Primary provider (Gemini)
2. Fallback providers (OpenAI, Anthropic)
3. Local fallback (Ollama)
"""

import asyncio
import logging
import time
from typing import Optional, List, Dict, Any
from datetime import datetime

from .provider import LLMProvider, ProviderType
from .models import ProviderHealth
from .exceptions import CircuitBreakerOpen, ProviderError

logger = logging.getLogger(__name__)


class ProviderManager:
    """
    Manages LLM providers with advanced features.
    Singleton pattern for global access.
    """

    _instance: Optional["ProviderManager"] = None
    _lock = asyncio.Lock()

    def __new__(cls) -> "ProviderManager":
        """Singleton pattern."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize provider manager."""
        if hasattr(self, "_initialized"):
            return

        self._providers: Dict[ProviderType, LLMProvider] = {}
        self._provider_order: List[ProviderType] = []
        self._health: Dict[ProviderType, ProviderHealth] = {}
        self._circuit_breakers: Dict[ProviderType, dict] = {}
        self._rate_limiters: Dict[ProviderType, dict] = {}
        self._initialized = False

        logger.info("ProviderManager initialized")

    async def register_provider(
        self,
        provider_type: ProviderType,
        provider: LLMProvider,
        priority: int = 0,
    ) -> None:
        """
        Register a provider.

        Args:
            provider_type: Type of provider
            provider: Provider instance
            priority: Execution priority (lower = higher priority)
        """
        async with self._lock:
            self._providers[provider_type] = provider
            self._provider_order.append(provider_type)
            self._provider_order.sort(
                key=lambda p: priority
            )

            self._health[provider_type] = ProviderHealth(provider=provider_type.value)
            self._circuit_breakers[provider_type] = {
                "is_open": False,
                "failure_count": 0,
                "last_failure": None,
                "reset_timeout": 60.0,
            }
            self._rate_limiters[provider_type] = {
                "requests_made": 0,
                "window_start": time.time(),
                "max_requests": 100,
                "window_seconds": 60,
            }

            logger.info(f"Registered provider: {provider_type.value}")

    async def get_provider(self) -> LLMProvider:
        """
        Get best available provider.
        Respects circuit breaker and health status.

        Returns:
            Available LLM provider

        Raises:
            ProviderError: If no providers available
        """
        async with self._lock:
            for provider_type in self._provider_order:
                if provider_type not in self._providers:
                    continue

                # Check circuit breaker
                cb = self._circuit_breakers[provider_type]
                if cb["is_open"]:
                    if time.time() - cb["last_failure"] > cb["reset_timeout"]:
                        cb["is_open"] = False
                        cb["failure_count"] = 0
                        logger.info(f"Circuit breaker reset for {provider_type.value}")
                    else:
                        continue

                # Check rate limit
                if not await self._check_rate_limit(provider_type):
                    logger.warning(f"Rate limit for {provider_type.value}")
                    continue

                provider = self._providers[provider_type]
                health = await self._check_health(provider_type)

                if health.is_healthy:
                    return provider

            raise ProviderError(
                provider="all",
                error_message="No providers available",
                is_retryable=True,
            )

    async def execute_with_retry(
        self,
        func,
        max_retries: int = 3,
        backoff: float = 2.0,
    ) -> Any:
        """
        Execute function with retry and exponential backoff.

        Args:
            func: Async function to execute
            max_retries: Maximum retry attempts
            backoff: Backoff multiplier

        Returns:
            Function result

        Raises:
            Exception: If all retries fail
        """
        last_error = None
        delay = 1.0

        for attempt in range(max_retries):
            try:
                result = await func()
                return result

            except CircuitBreakerOpen:
                raise

            except Exception as e:
                last_error = e
                logger.warning(
                    f"Attempt {attempt + 1} failed: {e}. Retrying in {delay}s..."
                )

                if attempt < max_retries - 1:
                    await asyncio.sleep(delay)
                    delay *= backoff

        raise last_error

    async def _check_health(
        self,
        provider_type: ProviderType,
    ) -> ProviderHealth:
        """Check provider health."""
        provider = self._providers[provider_type]

        try:
            health = await provider.health_check()
            self._health[provider_type] = ProviderHealth(
                provider=provider_type.value,
                is_healthy=health.get("healthy", True),
            )
            return self._health[provider_type]

        except Exception as e:
            logger.error(f"Health check failed for {provider_type.value}: {e}")
            self._health[provider_type].is_healthy = False
            return self._health[provider_type]

    async def _check_rate_limit(self, provider_type: ProviderType) -> bool:
        """Check if within rate limit."""
        limiter = self._rate_limiters[provider_type]
        now = time.time()

        # Reset window if needed
        if now - limiter["window_start"] > limiter["window_seconds"]:
            limiter["requests_made"] = 0
            limiter["window_start"] = now

        # Check limit
        if limiter["requests_made"] >= limiter["max_requests"]:
            return False

        limiter["requests_made"] += 1
        return True

    async def record_success(self, provider_type: ProviderType, latency_ms: float) -> None:
        """Record successful request."""
        async with self._lock:
            if provider_type in self._health:
                health = self._health[provider_type]
                health.success_count += 1
                health.avg_latency_ms = (
                    health.avg_latency_ms * 0.9 + latency_ms * 0.1
                )

    async def record_failure(self, provider_type: ProviderType) -> None:
        """Record failed request."""
        async with self._lock:
            if provider_type not in self._circuit_breakers:
                return

            cb = self._circuit_breakers[provider_type]
            cb["failure_count"] += 1
            cb["last_failure"] = time.time()

            if cb["failure_count"] >= 10:  # Threshold
                cb["is_open"] = True
                logger.error(
                    f"Circuit breaker opened for {provider_type.value} "
                    f"after {cb['failure_count']} failures"
                )

            if provider_type in self._health:
                self._health[provider_type].error_count += 1

    async def get_health_status(self) -> Dict[str, dict]:
        """Get health status of all providers."""
        async with self._lock:
            return {
                provider.value: self._health[provider_type].to_dict()
                for provider_type, provider in ProviderType.__members__.items()
                if provider_type in self._health
            }

    async def shutdown(self) -> None:
        """Shutdown provider manager."""
        async with self._lock:
            self._providers.clear()
            logger.info("ProviderManager shutdown complete")


# Global provider manager
_provider_manager: Optional[ProviderManager] = None


async def get_provider_manager() -> ProviderManager:
    """Get global provider manager."""
    global _provider_manager
    if _provider_manager is None:
        _provider_manager = ProviderManager()
    return _provider_manager
