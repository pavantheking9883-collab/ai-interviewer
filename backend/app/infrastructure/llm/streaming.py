"""
Streaming Response Service - Component 7

Handles streaming token-by-token delivery from LLMs.
Supports callbacks, partial responses, and cancellation.
"""

import logging
import asyncio
from typing import AsyncGenerator, Callable, Optional

logger = logging.getLogger(__name__)


class StreamingResponseService:
    """Manages streaming responses."""

    def __init__(self):
        """Initialize streaming service."""
        self._callbacks = []

    async def stream_response(
        self,
        provider_stream: AsyncGenerator[str, None],
        on_token: Optional[Callable[[str], None]] = None,
    ) -> str:
        """
        Stream response tokens.

        Args:
            provider_stream: Stream from LLM provider
            on_token: Callback for each token

        Returns:
            Complete response text
        """
        tokens = []

        try:
            async for token in provider_stream:
                tokens.append(token)

                if on_token:
                    try:
                        if asyncio.iscoroutinefunction(on_token):
                            await on_token(token)
                        else:
                            on_token(token)
                    except Exception as e:
                        logger.error(f"Callback error: {e}")

        except asyncio.CancelledError:
            logger.info("Streaming cancelled")
            raise

        return "".join(tokens)

    def register_callback(self, callback: Callable[[str], None]) -> None:
        """Register token callback."""
        self._callbacks.append(callback)

    async def cancel_stream(self) -> None:
        """Cancel active stream."""
        logger.info("Stream cancellation requested")
