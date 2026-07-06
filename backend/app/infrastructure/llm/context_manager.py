"""
Context Manager - Component 5

Collects and merges all context from different sources.
Prepares complete context object for LLM queries.
"""

import logging
from typing import Optional

from .models import LLMContext, CandidateInfo, InterviewConfig, MessageRole
from .memory import ConversationMemory

logger = logging.getLogger(__name__)


class ContextManager:
    """Manages context collection and merging."""

    def __init__(self, memory: Optional[ConversationMemory] = None):
        """
        Initialize context manager.

        Args:
            memory: Optional conversation memory
        """
        self.memory = memory or ConversationMemory()

    async def create_context(
        self,
        transcript: str,
        session_id: str,
        interview_stage: str,
        interview_config: Optional[InterviewConfig] = None,
        candidate_info: Optional[CandidateInfo] = None,
        resume_summary: Optional[str] = None,
        jd_summary: Optional[str] = None,
        system_prompt: Optional[str] = None,
    ) -> LLMContext:
        """
        Create complete LLM context.

        Args:
            transcript: Current transcript
            session_id: Interview session ID
            interview_stage: Current stage
            interview_config: Interview configuration
            candidate_info: Candidate information
            resume_summary: Resume summary
            jd_summary: Job description summary
            system_prompt: Custom system prompt

        Returns:
            Complete LLMContext
        """
        context = LLMContext(
            transcript=transcript,
            conversation_history=self.memory.get_messages(),
            interview_stage=interview_stage,
            interview_config=interview_config,
            candidate_info=candidate_info,
            resume_summary=resume_summary,
            jd_summary=jd_summary,
            system_prompt=system_prompt or "",
        )

        logger.info(
            f"Context created: stage={interview_stage}, "
            f"messages={len(context.conversation_history)}"
        )

        return context

    async def update_memory(
        self,
        user_transcript: str,
        assistant_response: str,
        user_tokens: int = 0,
        response_tokens: int = 0,
    ) -> None:
        """
        Update conversation memory after exchange.

        Args:
            user_transcript: User's speech (transcript)
            assistant_response: Assistant's response
            user_tokens: Estimated tokens for user input
            response_tokens: Estimated tokens for response
        """
        self.memory.add_message(
            MessageRole.USER,
            user_transcript,
            user_tokens,
        )
        self.memory.add_message(
            MessageRole.ASSISTANT,
            assistant_response,
            response_tokens,
        )

        logger.debug("Memory updated with new exchange")

    def get_memory_statistics(self) -> dict:
        """Get memory statistics."""
        return self.memory.get_statistics()

    async def clear_memory(self) -> None:
        """Clear conversation memory."""
        self.memory.clear()
        logger.info("Conversation memory cleared")
