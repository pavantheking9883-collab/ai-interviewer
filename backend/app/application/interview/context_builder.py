"""
Prompt Context Builder - Component 8

Merges all available interview context into a single payload
optimised for Phase 10 (LLM Service).

Never calls Phase 10 directly; returns the prepared context dict.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from .config import get_interview_config
from .memory import InterviewMemory
from .models import (
    CandidateProfile,
    Difficulty,
    InterviewSession,
    QAPair,
    Topic,
)

logger = logging.getLogger(__name__)

# Characters per token approximation (conservative)
_CHARS_PER_TOKEN = 4


@dataclass
class LLMContextPayload:
    """
    Ready-to-use context object for Phase 10.

    Phase 10's LLMService / ContextManager expects fields:
      transcript, conversation_history, interview_stage,
      interview_config, candidate_info, resume_summary,
      jd_summary, system_prompt.

    We mirror those names so Phase 10 can consume this directly.
    """

    # Required
    transcript: str
    interview_stage: str

    # Conversation (as plain dicts for cross-layer portability)
    conversation_snippet: str = ""

    # Candidate & role
    candidate_name: str = ""
    candidate_level: str = "mid"
    target_role: str = ""
    experience_years: int = 0

    # Interview specifics
    interview_type: str = "technical"
    current_topic: str = ""
    current_difficulty: str = "medium"
    current_question_number: int = 0
    remaining_minutes: float = 60.0
    max_questions: int = 20

    # Summaries
    resume_summary: Optional[str] = None
    jd_summary: Optional[str] = None
    topic_summaries: Dict[str, str] = field(default_factory=dict)
    strong_skills: List[str] = field(default_factory=list)
    weak_skills: List[str] = field(default_factory=list)

    # System prompt built by this builder
    system_prompt: str = ""

    # Token estimate (for Phase 10's token budget checks)
    estimated_tokens: int = 0

    # Timestamp
    built_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "transcript": self.transcript,
            "interview_stage": self.interview_stage,
            "conversation_snippet": self.conversation_snippet,
            "candidate": {
                "name": self.candidate_name,
                "level": self.candidate_level,
                "target_role": self.target_role,
                "experience_years": self.experience_years,
                "strong_skills": self.strong_skills,
                "weak_skills": self.weak_skills,
            },
            "interview": {
                "type": self.interview_type,
                "topic": self.current_topic,
                "difficulty": self.current_difficulty,
                "question_number": self.current_question_number,
                "remaining_minutes": self.remaining_minutes,
                "max_questions": self.max_questions,
            },
            "summaries": {
                "resume": self.resume_summary,
                "jd": self.jd_summary,
                "topics": self.topic_summaries,
            },
            "system_prompt": self.system_prompt,
            "estimated_tokens": self.estimated_tokens,
        }


class ContextBuilder:
    """
    Assembles a LLMContextPayload from all available interview data.
    """

    # System-prompt skeleton; kept here so prompts are NOT hardcoded
    # anywhere else in the orchestration layer.
    _SYSTEM_PROMPT_TEMPLATE = (
        "You are a professional AI interviewer conducting a {interview_type} interview "
        "for a {level} {role} position.\n\n"
        "Current stage  : {stage}\n"
        "Topic          : {topic}\n"
        "Difficulty     : {difficulty}\n"
        "Q #{q_num} of {max_q}\n"
        "Time remaining : {remaining:.0f} min\n\n"
        "{resume_section}"
        "{jd_section}"
        "{skills_section}"
        "Your goal: ask one clear, focused question appropriate for the current "
        "topic and difficulty. Do NOT evaluate or score the candidate. "
        "Do NOT ask multiple questions at once."
    )

    def __init__(self) -> None:
        self._config = get_interview_config()

    def build(
        self,
        *,
        session: InterviewSession,
        transcript: str,
        memory: InterviewMemory,
        interview_stage: str = "question",
        conversation_pairs: int = 6,
    ) -> LLMContextPayload:
        """
        Build the complete context payload.

        Args:
            session:            Active interview session.
            transcript:         Latest candidate transcript (Phase 9 output).
            memory:             Interview memory instance.
            interview_stage:    Logical stage label (greeting / question /
                                follow_up / closing).
            conversation_pairs: How many recent Q&A pairs to include.

        Returns:
            LLMContextPayload ready for Phase 10.
        """
        candidate: Optional[CandidateProfile] = session.candidate
        topic: Optional[Topic] = session.current_topic

        # ── Conversation snippet ─────────────────────────────────────────
        snippet = memory.build_conversation_snippet(conversation_pairs)

        # ── Topic summaries ──────────────────────────────────────────────
        topic_summaries = memory.get_topic_summaries()

        # ── Skills ──────────────────────────────────────────────────────
        strong = memory.get_strong_skills()
        weak = memory.get_weak_skills()

        # ── System prompt ────────────────────────────────────────────────
        system_prompt = self._build_system_prompt(
            session=session,
            candidate=candidate,
            topic=topic,
            stage=interview_stage,
            strong_skills=strong,
            weak_skills=weak,
        )

        # ── Token estimate ────────────────────────────────────────────────
        total_text = system_prompt + snippet + transcript
        if session.candidate and session.candidate.resume_summary:
            total_text += session.candidate.resume_summary
        if session.candidate and session.candidate.jd_summary:
            total_text += session.candidate.jd_summary
        estimated_tokens = len(total_text) // _CHARS_PER_TOKEN

        payload = LLMContextPayload(
            transcript=transcript,
            interview_stage=interview_stage,
            conversation_snippet=snippet,
            candidate_name=candidate.name if candidate else "",
            candidate_level=candidate.level if candidate else "mid",
            target_role=candidate.target_role if candidate else "",
            experience_years=candidate.experience_years if candidate else 0,
            interview_type=session.interview_type.value,
            current_topic=topic.display_name if topic else "",
            current_difficulty=session.difficulty.value,
            current_question_number=session.current_question_number,
            remaining_minutes=session.remaining_minutes,
            max_questions=self._config.max_questions,
            resume_summary=candidate.resume_summary if candidate else None,
            jd_summary=candidate.jd_summary if candidate else None,
            topic_summaries=topic_summaries,
            strong_skills=strong,
            weak_skills=weak,
            system_prompt=system_prompt,
            estimated_tokens=estimated_tokens,
        )

        logger.debug(
            "Context built: stage=%s topic=%s tokens≈%d",
            interview_stage,
            payload.current_topic,
            estimated_tokens,
        )
        return payload

    # ------------------------------------------------------------------ #
    #  Private                                                             #
    # ------------------------------------------------------------------ #

    def _build_system_prompt(
        self,
        *,
        session: InterviewSession,
        candidate: Optional[CandidateProfile],
        topic: Optional[Topic],
        stage: str,
        strong_skills: List[str],
        weak_skills: List[str],
    ) -> str:
        resume_section = (
            f"Resume summary:\n{candidate.resume_summary}\n\n"
            if candidate and candidate.resume_summary
            else ""
        )
        jd_section = (
            f"Job description summary:\n{candidate.jd_summary}\n\n"
            if candidate and candidate.jd_summary
            else ""
        )
        skills_parts = []
        if strong_skills:
            skills_parts.append(f"Strong skills detected: {', '.join(strong_skills)}.")
        if weak_skills:
            skills_parts.append(f"Areas to probe further: {', '.join(weak_skills)}.")
        skills_section = ("\n".join(skills_parts) + "\n\n") if skills_parts else ""

        return self._SYSTEM_PROMPT_TEMPLATE.format(
            interview_type=session.interview_type.value,
            level=candidate.level if candidate else "mid",
            role=candidate.target_role if candidate else "Software Engineer",
            stage=stage,
            topic=topic.display_name if topic else "General",
            difficulty=session.difficulty.value,
            q_num=session.current_question_number,
            max_q=self._config.max_questions,
            remaining=session.remaining_minutes,
            resume_section=resume_section,
            jd_section=jd_section,
            skills_section=skills_section,
        )
