"""
Emotion-Adaptive Speech Engine

Dynamically adjusts voice characteristics based on:
  - Interview state (starting, mid, ending)
  - Candidate performance score
  - Detected sentiment (stressed, confident, confused)
  - Interview type (technical, HR, behavioral)
  - Question difficulty level

Emotions Supported:
  - Professional, Friendly, Encouraging, Empathetic
  - Confident, Neutral, Technical, Calm, Serious, Excited
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class EmotionType(str, Enum):
    """Supported emotion types."""
    
    PROFESSIONAL = "professional"
    FRIENDLY = "friendly"
    ENCOURAGING = "encouraging"
    EMPATHETIC = "empathetic"
    CONFIDENT = "confident"
    NEUTRAL = "neutral"
    TECHNICAL = "technical"
    CALM = "calm"
    SERIOUS = "serious"
    EXCITED = "excited"


@dataclass
class InterviewContext:
    """Context for emotion selection."""
    
    interview_type: str
    interview_state: str  # starting, mid, ending
    question_number: int
    total_questions: int
    candidate_score: float  # 0.0-1.0
    difficulty_level: str  # easy, medium, hard, expert
    sentiment: Optional[str] = None  # stressed, confident, confused
    topic: Optional[str] = None


@dataclass
class EmotionProfile:
    """Voice characteristics for an emotion."""
    
    emotion: EmotionType
    voice_style: str
    rate: str  # e.g., "+10%"
    pitch: str  # e.g., "+5Hz"
    volume: str  # e.g., "+0%"
    description: str


class EmotionEngine:
    """
    Selects appropriate emotion based on interview context.
    
    Uses rule-based and heuristic approaches for optimal voice adaptation.
    """
    
    def __init__(self):
        """Initialize emotion engine with predefined profiles."""
        self._emotion_profiles = self._initialize_profiles()
        logger.info("EmotionEngine initialized with emotion profiles")
    
    def _initialize_profiles(self) -> dict[EmotionType, EmotionProfile]:
        """Initialize emotion profiles."""
        return {
            EmotionType.PROFESSIONAL: EmotionProfile(
                emotion=EmotionType.PROFESSIONAL,
                voice_style="professional",
                rate="+0%",
                pitch="+0Hz",
                volume="+0%",
                description="Formal, clear, authoritative",
            ),
            EmotionType.FRIENDLY: EmotionProfile(
                emotion=EmotionType.FRIENDLY,
                voice_style="friendly",
                rate="+5%",
                pitch="+2Hz",
                volume="+0%",
                description="Warm, approachable, welcoming",
            ),
            EmotionType.ENCOURAGING: EmotionProfile(
                emotion=EmotionType.ENCOURAGING,
                voice_style="cheerful",
                rate="+8%",
                pitch="+5Hz",
                volume="+3%",
                description="Uplifting, positive, supportive",
            ),
            EmotionType.EMPATHETIC: EmotionProfile(
                emotion=EmotionType.EMPATHETIC,
                voice_style="empathetic",
                rate="-5%",
                pitch="+2Hz",
                volume="-2%",
                description="Understanding, compassionate, caring",
            ),
            EmotionType.CONFIDENT: EmotionProfile(
                emotion=EmotionType.CONFIDENT,
                voice_style="confident",
                rate="+0%",
                pitch="+0Hz",
                volume="+5%",
                description="Assured, decisive, clear",
            ),
            EmotionType.NEUTRAL: EmotionProfile(
                emotion=EmotionType.NEUTRAL,
                voice_style="neutral",
                rate="+0%",
                pitch="+0Hz",
                volume="+0%",
                description="Balanced, objective, standard",
            ),
            EmotionType.TECHNICAL: EmotionProfile(
                emotion=EmotionType.TECHNICAL,
                voice_style="professional",
                rate="-10%",
                pitch="-2Hz",
                volume="+0%",
                description="Precise, methodical, detailed",
            ),
            EmotionType.CALM: EmotionProfile(
                emotion=EmotionType.CALM,
                voice_style="calm",
                rate="-8%",
                pitch="-3Hz",
                volume="-2%",
                description="Soothing, relaxed, steady",
            ),
            EmotionType.SERIOUS: EmotionProfile(
                emotion=EmotionType.SERIOUS,
                voice_style="serious",
                rate="-10%",
                pitch="-5Hz",
                volume="+2%",
                description="Grave, important, weighty",
            ),
            EmotionType.EXCITED: EmotionProfile(
                emotion=EmotionType.EXCITED,
                voice_style="excited",
                rate="+15%",
                pitch="+8Hz",
                volume="+5%",
                description="Enthusiastic, energetic, animated",
            ),
        }
    
    def select_emotion(self, context: InterviewContext) -> EmotionProfile:
        """
        Select appropriate emotion based on interview context.
        
        Decision logic:
          1. Interview type influences base emotion
          2. Candidate performance adjusts tone
          3. Question difficulty affects delivery
          4. Interview state modifies approach
          5. Sentiment detection overrides if needed
        
        Args:
            context: Interview context information
        
        Returns:
            EmotionProfile for selected emotion
        """
        # Default emotion
        emotion = EmotionType.NEUTRAL
        
        # 1. Interview type-based selection
        interview_type_lower = context.interview_type.lower()
        
        if interview_type_lower in ['technical', 'coding', 'system_design']:
            emotion = EmotionType.TECHNICAL
        elif interview_type_lower in ['hr', 'behavioral']:
            emotion = EmotionType.FRIENDLY
        elif interview_type_lower in ['leadership', 'management']:
            emotion = EmotionType.PROFESSIONAL
        
        # 2. Interview state adjustments
        if context.interview_state == 'starting':
            # Welcoming at start
            emotion = EmotionType.FRIENDLY
        
        elif context.interview_state == 'ending':
            # Professional conclusion
            if context.candidate_score > 0.7:
                emotion = EmotionType.ENCOURAGING
            else:
                emotion = EmotionType.PROFESSIONAL
        
        # 3. Candidate performance adjustments
        if context.candidate_score < 0.3:
            # Struggling candidate - be empathetic
            emotion = EmotionType.EMPATHETIC
        
        elif context.candidate_score > 0.8:
            # Excellent performance - be encouraging
            emotion = EmotionType.ENCOURAGING
        
        # 4. Difficulty level adjustments
        if context.difficulty_level in ['hard', 'expert']:
            # Difficult questions - be calm and clear
            if emotion == EmotionType.FRIENDLY:
                emotion = EmotionType.CALM
        
        # 5. Sentiment-based overrides
        if context.sentiment:
            sentiment_lower = context.sentiment.lower()
            
            if sentiment_lower == 'stressed':
                emotion = EmotionType.CALM
            elif sentiment_lower == 'confused':
                emotion = EmotionType.EMPATHETIC
            elif sentiment_lower == 'confident':
                emotion = EmotionType.PROFESSIONAL
        
        # 6. Topic-specific adjustments
        if context.topic:
            topic_lower = context.topic.lower()
            if 'algorithm' in topic_lower or 'data structure' in topic_lower:
                emotion = EmotionType.TECHNICAL
        
        profile = self._emotion_profiles[emotion]
        
        logger.info(
            f"Selected emotion: {emotion.value} "
            f"(interview={context.interview_type}, "
            f"score={context.candidate_score:.2f}, "
            f"difficulty={context.difficulty_level})"
        )
        
        return profile
    
    def get_profile(self, emotion: EmotionType) -> EmotionProfile:
        """Get emotion profile by type."""
        return self._emotion_profiles.get(emotion, self._emotion_profiles[EmotionType.NEUTRAL])
    
    def list_emotions(self) -> list[EmotionProfile]:
        """List all available emotion profiles."""
        return list(self._emotion_profiles.values())


# Global emotion engine singleton
_emotion_engine: Optional[EmotionEngine] = None


def get_emotion_engine() -> EmotionEngine:
    """Get global emotion engine singleton."""
    global _emotion_engine
    if _emotion_engine is None:
        _emotion_engine = EmotionEngine()
    return _emotion_engine
