"""
Prompt Builder - Component 3

Builds optimized prompts for LLM queries.
Handles templates, context injection, token estimation, and versioning.
"""

import logging
from typing import List, Optional
from jinja2 import Template

from .models import LLMContext, Message

logger = logging.getLogger(__name__)


class PromptBuilder:
    """Constructs optimized prompts for LLM."""

    # System prompt template
    SYSTEM_PROMPT_TEMPLATE = """You are an expert AI interview conductor for technical and behavioral interviews.

Your role:
- Ask clear, well-structured questions
- Listen carefully to candidate responses
- Ask follow-up questions when needed
- Provide constructive feedback
- Maintain a professional, friendly tone
- Be adaptive to candidate's level

Important:
- Do NOT evaluate or score the candidate
- Do NOT generate multiple questions at once
- Focus on one question and one response at a time
- Keep responses concise and professional
- Provide context when asking technical questions

Interview Stage: {{ interview_stage }}
Interview Type: {{ interview_type }}
Candidate Level: {{ candidate_level }}"""

    def __init__(self):
        """Initialize prompt builder."""
        self._template_cache = {}

    async def build_prompt(
        self,
        context: LLMContext,
        system_prompt_override: Optional[str] = None,
    ) -> tuple[str, int]:
        """
        Build complete prompt with context.

        Args:
            context: LLMContext with all information
            system_prompt_override: Optional custom system prompt

        Returns:
            Tuple of (complete_prompt, estimated_tokens)
        """
        # Build system prompt
        if system_prompt_override:
            system_prompt = system_prompt_override
        else:
            system_prompt = await self._build_system_prompt(context)

        # Build conversation context
        conversation_context = await self._build_conversation_context(context)

        # Build current query
        current_query = await self._build_user_query(context)

        # Combine all
        complete_prompt = f"""{system_prompt}

---

{conversation_context}

---

CURRENT TRANSCRIPT:
{context.transcript}

"""

        # Estimate tokens (rough estimate: 1 token ~= 4 chars)
        estimated_tokens = len(complete_prompt) // 4

        logger.debug(f"Prompt built: {estimated_tokens} estimated tokens")

        return complete_prompt, estimated_tokens

    async def _build_system_prompt(self, context: LLMContext) -> str:
        """Build system prompt with context."""
        try:
            template = Template(self.SYSTEM_PROMPT_TEMPLATE)

            interview_type = context.interview_config.interview_type if context.interview_config else "interview"
            interview_stage = context.interview_stage
            candidate_level = context.candidate_info.level if context.candidate_info else "mid"

            rendered = template.render(
                interview_stage=interview_stage,
                interview_type=interview_type,
                candidate_level=candidate_level,
            )

            # Add resume context if available
            if context.resume_summary:
                rendered += f"\n\nCANDIDATE RESUME:\n{context.resume_summary}"

            # Add JD context if available
            if context.jd_summary:
                rendered += f"\n\nJOB DESCRIPTION:\n{context.jd_summary}"

            return rendered

        except Exception as e:
            logger.error(f"Error building system prompt: {e}")
            return self.SYSTEM_PROMPT_TEMPLATE

    async def _build_conversation_context(self, context: LLMContext) -> str:
        """Build conversation history context."""
        if not context.conversation_history:
            return "# Start of interview"

        lines = ["# Conversation History:"]

        for msg in context.conversation_history[-10:]:  # Last 10 messages
            prefix = "INTERVIEWER" if msg.role.value == "assistant" else "CANDIDATE"
            lines.append(f"{prefix}: {msg.content}")

        return "\n".join(lines)

    async def _build_user_query(self, context: LLMContext) -> str:
        """Build current user query."""
        candidate_name = context.candidate_info.name if context.candidate_info else "Candidate"

        return f"The candidate {candidate_name} just said: {context.transcript}"

    async def estimate_tokens(self, text: str) -> int:
        """
        Estimate token count for text.
        Rough approximation: ~4 characters = 1 token.

        Args:
            text: Text to estimate

        Returns:
            Estimated token count
        """
        return len(text) // 4

    async def validate_prompt_tokens(
        self,
        prompt: str,
        max_tokens: int = 8000,
    ) -> bool:
        """
        Validate prompt doesn't exceed token limit.

        Args:
            prompt: Prompt text
            max_tokens: Maximum allowed tokens

        Returns:
            True if valid, False otherwise
        """
        estimated = await self.estimate_tokens(prompt)
        return estimated <= max_tokens

    async def get_prompt_version(self) -> str:
        """Get current prompt builder version."""
        return "1.0.0"
