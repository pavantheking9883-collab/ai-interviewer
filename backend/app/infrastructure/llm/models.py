"""
LLM Data Models - Component 2

Pydantic models for LLM interactions.
Structured, validated data throughout the pipeline.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
import uuid


class MessageRole(str, Enum):
    """Message roles in conversation."""
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


class ProviderType(str, Enum):
    """Supported LLM providers."""
    GEMINI = "gemini"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OLLAMA = "ollama"
    OPENROUTER = "openrouter"
    AZURE = "azure"


@dataclass
class Message:
    """Single message in conversation."""
    
    role: MessageRole
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    tokens: Optional[int] = None
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "role": self.role.value,
            "content": self.content,
        }


@dataclass
class CandidateInfo:
    """Candidate information."""
    
    candidate_id: str
    name: str
    level: str  # junior, mid, senior, lead
    target_role: str
    skills: List[str] = field(default_factory=list)
    experience_years: int = 0


@dataclass
class InterviewConfig:
    """Interview configuration."""
    
    interview_id: str
    session_id: str
    interview_type: str  # technical, hr, behavioral
    duration_minutes: int = 60
    difficulty_level: str = "mid"  # junior, mid, senior
    topic: Optional[str] = None


@dataclass
class LLMContext:
    """Complete context for LLM query."""
    
    context_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # Input
    transcript: str
    
    # Conversation
    conversation_history: List[Message] = field(default_factory=list)
    
    # Interview Context
    interview_stage: str  # greeting, question, assessment, closing
    interview_config: Optional[InterviewConfig] = None
    
    # Candidate
    candidate_info: Optional[CandidateInfo] = None
    
    # Summaries
    resume_summary: Optional[str] = None
    jd_summary: Optional[str] = None
    
    # System
    system_prompt: str = ""
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    
    def conversation_summary(self) -> str:
        """Get formatted conversation history."""
        lines = []
        for msg in self.conversation_history:
            lines.append(f"{msg.role.value.upper()}: {msg.content}")
        return "\n".join(lines)


@dataclass
class CompletionResponse:
    """Raw response from LLM provider."""
    
    text: str
    finish_reason: str
    input_tokens: int
    output_tokens: int
    latency_ms: float
    model: str
    provider: str
    cached: bool = False


@dataclass
class LLMResponse:
    """Structured LLM response."""
    
    response_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # Content
    text: str = ""
    reasoning: Optional[str] = None
    
    # Metadata
    confidence: float = 0.0
    finish_reason: str = "stop"
    
    # Tokens
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    
    # Performance
    latency_ms: float = 0.0
    first_token_latency_ms: float = 0.0
    
    # Provider
    provider: str = ""
    model: str = ""
    cached: bool = False
    
    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    
    # Validation
    is_valid: bool = True
    validation_errors: List[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "response_id": self.response_id,
            "text": self.text,
            "reasoning": self.reasoning,
            "confidence": self.confidence,
            "tokens": {
                "input": self.input_tokens,
                "output": self.output_tokens,
                "total": self.total_tokens,
            },
            "latency_ms": self.latency_ms,
            "provider": self.provider,
            "model": self.model,
            "cached": self.cached,
            "valid": self.is_valid,
        }


@dataclass
class ProviderConfig:
    """Configuration for a specific provider."""
    
    provider_type: ProviderType
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model: str = ""
    max_retries: int = 3
    timeout_seconds: float = 10.0
    enabled: bool = True


@dataclass
class ProviderHealth:
    """Health status of a provider."""
    
    provider: str
    is_healthy: bool
    last_check: datetime = field(default_factory=datetime.now)
    error_count: int = 0
    success_count: int = 0
    avg_latency_ms: float = 0.0
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "provider": self.provider,
            "healthy": self.is_healthy,
            "error_count": self.error_count,
            "success_count": self.success_count,
            "avg_latency_ms": self.avg_latency_ms,
        }


@dataclass
class StreamEvent:
    """Single streaming event."""
    
    token: str
    is_final: bool = False
    latency_ms: float = 0.0
    token_count: int = 1
