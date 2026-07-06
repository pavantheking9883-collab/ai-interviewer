"""
Conversation Memory - Component 4

Manages conversation history with rolling window, summarization,
and automatic pruning to stay within token budget.
"""

import logging
from collections import deque
from typing import List, Optional
from datetime import datetime

from .models import Message, MessageRole

logger = logging.getLogger(__name__)


class ConversationMemory:
    """Manages conversation history with token budget."""

    def __init__(self, max_tokens: int = 8000, prune_ratio: float = 0.3):
        """
        Initialize conversation memory.

        Args:
            max_tokens: Maximum tokens for entire conversation
            prune_ratio: Ratio to prune when exceeding limit
        """
        self.max_tokens = max_tokens
        self.prune_ratio = prune_ratio
        self._messages: deque = deque(maxlen=100)  # Max 100 messages
        self._total_tokens = 0

    def add_message(self, role: MessageRole, content: str, tokens: int) -> None:
        """
        Add message to memory.

        Args:
            role: Message role
            content: Message content
            tokens: Estimated tokens
        """
        message = Message(role=role, content=content, tokens=tokens)
        self._messages.append(message)
        self._total_tokens += tokens

        logger.debug(f"Added message: {len(content)} chars, {tokens} tokens")

        # Prune if necessary
        if self._total_tokens > self.max_tokens:
            self._prune()

    def get_messages(self) -> List[Message]:
        """Get all messages in memory."""
        return list(self._messages)

    def get_last_n_messages(self, n: int) -> List[Message]:
        """Get last N messages."""
        return list(self._messages)[-n:]

    def get_conversation_summary(self) -> str:
        """
        Get formatted conversation summary.

        Returns:
            Formatted conversation text
        """
        lines = []
        for msg in self._messages:
            lines.append(f"{msg.role.value.upper()}: {msg.content}")
        return "\n".join(lines)

    def clear(self) -> None:
        """Clear all messages."""
        self._messages.clear()
        self._total_tokens = 0
        logger.info("Memory cleared")

    def get_statistics(self) -> dict:
        """Get memory statistics."""
        return {
            "total_messages": len(self._messages),
            "total_tokens": self._total_tokens,
            "token_budget": self.max_tokens,
            "utilization_percent": (self._total_tokens / self.max_tokens) * 100,
        }

    def _prune(self) -> None:
        """Prune oldest messages to stay within budget."""
        prune_count = max(1, int(len(self._messages) * self.prune_ratio))

        removed_tokens = 0
        for _ in range(prune_count):
            if self._messages:
                msg = self._messages.popleft()
                removed_tokens += msg.tokens or 0

        self._total_tokens -= removed_tokens
        logger.info(
            f"Pruned {prune_count} messages, freed {removed_tokens} tokens"
        )
