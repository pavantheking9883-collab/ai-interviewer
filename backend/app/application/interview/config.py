"""
Interview Orchestration Configuration - Component 13

Environment-based configuration for Interview Orchestration Layer.
All parameters configurable via environment variables.

Environment Variables:
  - INTERVIEW_DURATION_MINUTES (default: 60)
  - INTERVIEW_MAX_QUESTIONS (default: 20)
  - INTERVIEW_MAX_FOLLOWUPS (default: 3)
  - INTERVIEW_INITIAL_DIFFICULTY (default: medium)
  - INTERVIEW_TOPIC_ORDER (default: sequential)
  - INTERVIEW_ADAPTIVE_DIFFICULTY (default: true)
"""

from __future__ import annotations

import os
import logging
from dataclasses import dataclass, field
from typing import Optional, List

logger = logging.getLogger(__name__)


@dataclass
class InterviewConfig:
    """Interview orchestration configuration."""

    # Duration
    duration_minutes: int = 60
    max_questions: int = 20
    max_followups_per_question: int = 3
    timeout_minutes: int = 90

    # Difficulty
    initial_difficulty: str = "medium"  # easy, medium, hard, expert
    adaptive_difficulty: bool = True
    difficulty_increase_threshold: float = 0.8  # Score to increase difficulty
    difficulty_decrease_threshold: float = 0.4  # Score to decrease difficulty

    # Topics
    topic_order: str = "sequential"  # sequential, random, adaptive
    required_topics: List[str] = field(default_factory=lambda: ["introduction", "experience"])
    min_questions_per_topic: int = 2
    max_questions_per_topic: int = 5

    # Performance
    max_concurrent_interviews: int = 100
    orchestration_timeout_ms: int = 20  # <20ms target

    # Evaluation
    evaluation_strategy: str = "per_topic"  # per_answer, per_topic, end_only
    min_answer_length_words: int = 5

    # Timeouts
    question_timeout_seconds: float = 120.0
    silence_timeout_seconds: float = 30.0

    # Memory
    max_memory_pairs: int = 50
    memory_summary_threshold: int = 20

    @classmethod
    def from_env(cls) -> "InterviewConfig":
        """Load from environment variables."""
        return cls(
            duration_minutes=int(os.getenv("INTERVIEW_DURATION_MINUTES", "60")),
            max_questions=int(os.getenv("INTERVIEW_MAX_QUESTIONS", "20")),
            max_followups_per_question=int(os.getenv("INTERVIEW_MAX_FOLLOWUPS", "3")),
            timeout_minutes=int(os.getenv("INTERVIEW_TIMEOUT_MINUTES", "90")),
            initial_difficulty=os.getenv("INTERVIEW_INITIAL_DIFFICULTY", "medium"),
            adaptive_difficulty=os.getenv("INTERVIEW_ADAPTIVE_DIFFICULTY", "true").lower() == "true",
            topic_order=os.getenv("INTERVIEW_TOPIC_ORDER", "sequential"),
            max_concurrent_interviews=int(os.getenv("INTERVIEW_MAX_CONCURRENT", "100")),
            evaluation_strategy=os.getenv("INTERVIEW_EVAL_STRATEGY", "per_topic"),
        )

    def validate(self) -> bool:
        """Validate configuration."""
        errors = []

        if self.duration_minutes < 1:
            errors.append("duration_minutes must be >= 1")
        if self.max_questions < 1:
            errors.append("max_questions must be >= 1")
        if self.max_followups_per_question < 0:
            errors.append("max_followups_per_question must be >= 0")

        valid_difficulties = ["easy", "medium", "hard", "expert"]
        if self.initial_difficulty not in valid_difficulties:
            errors.append(f"initial_difficulty must be one of {valid_difficulties}")

        valid_orders = ["sequential", "random", "adaptive"]
        if self.topic_order not in valid_orders:
            errors.append(f"topic_order must be one of {valid_orders}")

        valid_strategies = ["per_answer", "per_topic", "end_only"]
        if self.evaluation_strategy not in valid_strategies:
            errors.append(f"evaluation_strategy must be one of {valid_strategies}")

        if errors:
            for err in errors:
                logger.error(f"Config error: {err}")
            return False

        logger.info("Interview configuration validated")
        return True

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "duration_minutes": self.duration_minutes,
            "max_questions": self.max_questions,
            "max_followups_per_question": self.max_followups_per_question,
            "initial_difficulty": self.initial_difficulty,
            "adaptive_difficulty": self.adaptive_difficulty,
            "topic_order": self.topic_order,
            "evaluation_strategy": self.evaluation_strategy,
        }


# Global configuration
_interview_config: Optional[InterviewConfig] = None


def get_interview_config() -> InterviewConfig:
    """Get or create global interview configuration."""
    global _interview_config
    if _interview_config is None:
        _interview_config = InterviewConfig.from_env()
        if not _interview_config.validate():
            logger.warning("Configuration validation failed, using defaults")
            _interview_config = InterviewConfig()
    return _interview_config


def set_interview_config(config: InterviewConfig) -> None:
    """Set global configuration."""
    global _interview_config
    _interview_config = config


def reset_interview_config() -> None:
    """Reset to environment-based configuration."""
    global _interview_config
    _interview_config = None
