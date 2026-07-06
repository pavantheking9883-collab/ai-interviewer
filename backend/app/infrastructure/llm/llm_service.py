"""
LLM Service - Component 6

Main orchestrator for LLM interactions.
Coordinates all sub-components (context, prompt, validation, caching, etc).

Async-only, streaming-capable, fully instrumented.
"""

import asyncio
import logging
import time
from typing import Optional, AsyncGenerator

from .config import get_llm_config
from .models import LLMContext, LLMResponse, MessageRole
from .provider_manager import get_provider_manager
from .prompt_builder import PromptBuilder
from .context_manager import ContextManager
from .validator import ResponseValidator
from .safety import SafetyLayer
from .cache import CacheManager
from .memory import ConversationMemory
from .metrics import get_metrics_collector
from .performance import get_performance_monitor
from .events import get_llm_event_bus
from .exceptions import ValidationError, SafetyError

logger = logging.getLogger(__name__)


class LLMService:
    """
    Main LLM service orchestrating all operations.
    Entry point for LLM interactions.
    """

    def __init__(self):
        """Initialize LLM service."""
        self._config = get_llm_config()
        self._prompt_builder = PromptBuilder()
        self._context_manager = ContextManager(ConversationMemory(max_tokens=self._config.max_context_tokens))
        self._validator = ResponseValidator()
        self._safety_layer = SafetyLayer()
        self._cache = CacheManager()
        self._metrics = get_metrics_collector()
        self._performance = get_performance_monitor()
        self._event_bus = get_llm_event_bus()
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize LLM service."""
        if self._initialized:
            return

        try:
            manager = await get_provider_manager()
            # Providers would be registered here
            self._initialized = True
            logger.info("LLMService initialized")
        except Exception as e:
            logger.error(f"Failed to initialize LLMService: {e}")
            raise

    async def generate_response(
        self,
        context: LLMContext,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stream: bool = True,
    ) -> LLMResponse:
        """
        Generate intelligent response from LLM.

        Args:
            context: LLMContext with all information
            temperature: Override default temperature
            max_tokens: Override default max tokens
            stream: Use streaming if available

        Returns:
            LLMResponse with generated text and metadata
        """
        if not self._initialized:
            await self.initialize()

        start_time = time.time()
        response = LLMResponse()

        try:
            # 1. Safety check on input
            await self._event_bus.publish_llm_started(context_id=context.context_id)

            if self._config.safety_enabled:
                await self._safety_layer.check_input(context.transcript)

            # 2. Check cache
            cache_key = f"{context.interview_stage}:{context.transcript[:100]}"
            cached_response = await self._cache.get(cache_key)
            if cached_response:
                response.cached = True
                response.text = cached_response["text"]
                response.latency_ms = (time.time() - start_time) * 1000
                await self._event_bus.publish_llm_completed(
                    context_id=context.context_id,
                    response=response,
                )
                return response

            # 3. Build optimized prompt
            prompt, estimated_tokens = await self._prompt_builder.build_prompt(context)
            
            # 4. Validate prompt tokens
            if not await self._prompt_builder.validate_prompt_tokens(
                prompt,
                max_tokens=self._config.max_context_tokens,
            ):
                raise ValidationError(
                    "Prompt exceeds maximum token limit"
                )

            # 5. Get provider
            manager = await get_provider_manager()
            provider = await manager.get_provider()

            # 6. Call LLM
            temperature = temperature or self._config.temperature
            max_tokens = max_tokens or self._config.max_tokens

            messages = [
                {"role": "system", "content": context.system_prompt},
                {"role": "user", "content": prompt},
            ]

            if stream and self._config.streaming_enabled:
                response.text = await self._stream_response(provider, messages, temperature, max_tokens)
            else:
                completion = await provider.complete(
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=False,
                )
                response.text = completion["text"]
                response.input_tokens = completion.get("input_tokens", 0)
                response.output_tokens = completion.get("output_tokens", 0)

            # 7. Validate response
            validation = await self._validator.validate(response.text)
            if not validation.is_valid:
                raise ValidationError(
                    validation.reason,
                    validation_errors=validation.errors,
                )

            response.is_valid = True
            response.provider = provider.provider_type.value
            response.model = provider.model
            response.latency_ms = (time.time() - start_time) * 1000

            # 8. Cache response
            if self._config.caching_enabled:
                await self._cache.set(cache_key, {"text": response.text})

            # 9. Update memory
            total_tokens = response.input_tokens + response.output_tokens
            await self._context_manager.update_memory(
                context.transcript,
                response.text,
                estimated_tokens,
                response.output_tokens,
            )

            # 10. Record metrics
            await self._metrics.record_llm_request(
                provider=response.provider,
                latency_ms=response.latency_ms,
                input_tokens=response.input_tokens,
                output_tokens=response.output_tokens,
            )

            # 11. Publish completion event
            await self._event_bus.publish_llm_completed(
                context_id=context.context_id,
                response=response,
            )

            logger.info(
                f"Response generated: {len(response.text)} chars, "
                f"{response.latency_ms:.0f}ms latency"
            )

            return response

        except Exception as e:
            response.is_valid = False
            response.validation_errors.append(str(e))
            await self._event_bus.publish_llm_failed(
                context_id=context.context_id,
                error=e,
            )
            logger.error(f"Error generating response: {e}")
            raise

    async def _stream_response(
        self,
        provider,
        messages: list,
        temperature: float,
        max_tokens: int,
    ) -> str:
        """Stream response from provider."""
        text_parts = []

        async for token in provider.complete(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        ):
            text_parts.append(token)
            await self._event_bus.publish_llm_streaming(token=token)

        return "".join(text_parts)

    async def shutdown(self) -> None:
        """Shutdown LLM service."""
        await self._context_manager.clear_memory()
        self._initialized = False
        logger.info("LLMService shutdown complete")
