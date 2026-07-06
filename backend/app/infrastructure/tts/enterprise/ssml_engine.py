"""
Smart SSML Engine

Dynamically generates optimized SSML markup for natural speech.

Features:
  - Automatic pause prediction
  - Prosody optimization (rate, pitch, volume)
  - Emphasis detection and application
  - Sentence boundary detection
  - Question intonation
  - Technical term pronunciation
  - Breathing pauses
  - Emotion-aware adjustments

Uses NLP to analyze text and generate appropriate SSML tags.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class PauseStrength(str, Enum):
    """SSML pause strength levels."""
    
    NONE = "none"
    X_WEAK = "x-weak"
    WEAK = "weak"
    MEDIUM = "medium"
    STRONG = "strong"
    X_STRONG = "x-strong"


class EmphasisLevel(str, Enum):
    """SSML emphasis levels."""
    
    NONE = "none"
    REDUCED = "reduced"
    MODERATE = "moderate"
    STRONG = "strong"


@dataclass
class SSMLConfig:
    """Configuration for SSML generation."""
    
    enable_pauses: bool = True
    enable_emphasis: bool = True
    enable_prosody: bool = True
    enable_breathing: bool = True
    question_intonation: bool = True
    technical_pronunciation: bool = True
    
    # Pause timings (milliseconds)
    comma_pause_ms: int = 200
    period_pause_ms: int = 400
    question_pause_ms: int = 300
    breathing_pause_ms: int = 500


class SmartSSMLEngine:
    """
    Enterprise-grade SSML generation engine.
    
    Analyzes text using NLP and generates optimized SSML markup.
    """
    
    def __init__(self, config: Optional[SSMLConfig] = None):
        """Initialize SSML engine."""
        self.config = config or SSMLConfig()
        
        # Sentence boundary patterns
        self._sentence_enders = re.compile(r'[.!?]+')
        self._comma_pattern = re.compile(r',')
        self._question_words = {'what', 'where', 'when', 'why', 'how', 'who', 'which'}
        
        # Technical terms requiring special pronunciation
        self._tech_terms = {
            'FastAPI': '<phoneme alphabet="ipa" ph="fæst eɪ piː aɪ">FastAPI</phoneme>',
            'Kubernetes': '<phoneme alphabet="ipa" ph="kuːbərˈneɪtɪz">Kubernetes</phoneme>',
            'PostgreSQL': '<phoneme alphabet="ipa" ph="poʊstɡrɛs kjuː ɛl">PostgreSQL</phoneme>',
            'Redis': '<phoneme alphabet="ipa" ph="rɛdɪs">Redis</phoneme>',
            'Docker': '<phoneme alphabet="ipa" ph="dɑːkər">Docker</phoneme>',
            'PyTorch': '<phoneme alphabet="ipa" ph="paɪ tɔːrtʃ">PyTorch</phoneme>',
            'TensorFlow': '<phoneme alphabet="ipa" ph="tɛnsər floʊ">TensorFlow</phoneme>',
            'TypeScript': '<phoneme alphabet="ipa" ph="taɪp skrɪpt">TypeScript</phoneme>',
            'GraphQL': '<phoneme alphabet="ipa" ph="ɡræf kjuː ɛl">GraphQL</phoneme>',
            'MongoDB': '<phoneme alphabet="ipa" ph="mɑːŋɡoʊ diː biː">MongoDB</phoneme>',
        }
        
        logger.info("SmartSSMLEngine initialized")
    
    def generate(
        self,
        text: str,
        emotion: Optional[str] = None,
        speaking_rate: Optional[str] = None,
    ) -> str:
        """
        Generate optimized SSML from text.
        
        Args:
            text: Input text
            emotion: Emotion style (friendly, professional, etc.)
            speaking_rate: Override speaking rate
        
        Returns:
            SSML-enriched text
        """
        if not text.strip():
            return text
        
        ssml_text = text
        
        # Apply technical pronunciation
        if self.config.technical_pronunciation:
            ssml_text = self._apply_technical_pronunciation(ssml_text)
        
        # Add pauses
        if self.config.enable_pauses:
            ssml_text = self._add_pauses(ssml_text)
        
        # Add emphasis
        if self.config.enable_emphasis:
            ssml_text = self._add_emphasis(ssml_text)
        
        # Add question intonation
        if self.config.question_intonation and ssml_text.strip().endswith('?'):
            ssml_text = self._add_question_intonation(ssml_text)
        
        # Wrap in prosody if needed
        if self.config.enable_prosody and (emotion or speaking_rate):
            ssml_text = self._wrap_prosody(ssml_text, emotion, speaking_rate)
        
        logger.debug(f"Generated SSML: {ssml_text[:100]}...")
        return ssml_text
    
    def _apply_technical_pronunciation(self, text: str) -> str:
        """Apply phonetic pronunciation for technical terms."""
        for term, phoneme in self._tech_terms.items():
            # Case-insensitive replacement
            pattern = re.compile(re.escape(term), re.IGNORECASE)
            text = pattern.sub(phoneme, text)
        
        return text
    
    def _add_pauses(self, text: str) -> str:
        """Add pauses at sentence boundaries."""
        # Period pauses
        text = self._sentence_enders.sub(
            lambda m: f'{m.group()}<break time="{self.config.period_pause_ms}ms"/>',
            text
        )
        
        # Comma pauses
        text = self._comma_pattern.sub(
            f',<break time="{self.config.comma_pause_ms}ms"/>',
            text
        )
        
        # Breathing pauses for long sentences (>100 chars)
        if self.config.enable_breathing and len(text) > 100:
            # Add breathing pause after conjunctions in long sentences
            text = re.sub(
                r'\b(and|but|or|however|therefore)\b',
                rf'\1<break time="{self.config.breathing_pause_ms}ms"/>',
                text,
                count=1  # Only first occurrence
            )
        
        return text
    
    def _add_emphasis(self, text: str) -> str:
        """Add emphasis to important words."""
        # Emphasize words in ALL CAPS
        text = re.sub(
            r'\b([A-Z]{2,})\b',
            r'<emphasis level="strong">\1</emphasis>',
            text
        )
        
        # Emphasize words with *asterisks*
        text = re.sub(
            r'\*([^*]+)\*',
            r'<emphasis level="moderate">\1</emphasis>',
            text
        )
        
        # Emphasize superlatives
        superlatives = ['best', 'worst', 'most', 'least', 'excellent', 'critical', 'important']
        for word in superlatives:
            pattern = re.compile(rf'\b({word})\b', re.IGNORECASE)
            text = pattern.sub(r'<emphasis level="moderate">\1</emphasis>', text)
        
        return text
    
    def _add_question_intonation(self, text: str) -> str:
        """Add appropriate intonation for questions."""
        # Check if it's a yes/no question (rising intonation)
        first_word = text.strip().split()[0].lower() if text.strip() else ""
        
        if first_word in {'is', 'are', 'do', 'does', 'did', 'can', 'could', 'would', 'should', 'will'}:
            # Yes/no question - rising intonation
            text = f'<prosody pitch="+5Hz">{text}</prosody>'
        
        elif any(word in text.lower() for word in self._question_words):
            # Wh-question - slight emphasis on question word
            for word in self._question_words:
                pattern = re.compile(rf'\b({word})\b', re.IGNORECASE)
                text = pattern.sub(r'<emphasis level="moderate">\1</emphasis>', text, count=1)
        
        return text
    
    def _wrap_prosody(
        self,
        text: str,
        emotion: Optional[str],
        speaking_rate: Optional[str],
    ) -> str:
        """Wrap text in prosody tags."""
        prosody_attrs = []
        
        if speaking_rate:
            prosody_attrs.append(f'rate="{speaking_rate}"')
        
        # Emotion-based prosody
        if emotion:
            emotion_lower = emotion.lower()
            if emotion_lower == 'excited':
                prosody_attrs.extend(['rate="+10%"', 'pitch="+5Hz"'])
            elif emotion_lower == 'calm':
                prosody_attrs.extend(['rate="-5%"', 'pitch="-2Hz"'])
            elif emotion_lower == 'empathetic':
                prosody_attrs.append('pitch="+2Hz"')
            elif emotion_lower == 'serious':
                prosody_attrs.extend(['rate="-10%"', 'pitch="-5Hz"'])
        
        if prosody_attrs:
            attrs_str = ' '.join(prosody_attrs)
            text = f'<prosody {attrs_str}>{text}</prosody>'
        
        return text
    
    def validate_ssml(self, ssml: str) -> tuple[bool, Optional[str]]:
        """
        Validate generated SSML.
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check for balanced tags
        open_tags = re.findall(r'<([^/>]+)>', ssml)
        close_tags = re.findall(r'</([^>]+)>', ssml)
        
        if len(open_tags) != len(close_tags):
            return False, "Unbalanced SSML tags"
        
        # Check for invalid characters
        invalid_chars = ['<script', 'javascript:', 'onerror=']
        for char in invalid_chars:
            if char in ssml.lower():
                return False, f"Invalid content detected: {char}"
        
        return True, None


# Global SSML engine singleton
_ssml_engine: Optional[SmartSSMLEngine] = None


def get_ssml_engine() -> SmartSSMLEngine:
    """Get global SSML engine singleton."""
    global _ssml_engine
    if _ssml_engine is None:
        _ssml_engine = SmartSSMLEngine()
    return _ssml_engine
