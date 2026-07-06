"""
Voice Persona Manager - Component 12

Manages interviewer personas with voice profiles.
Each persona has distinct voice characteristics.

Personas:
  - Professional HR
  - Friendly HR
  - Senior Engineer
  - Tech Lead
  - Architect
  - Engineering Manager

Note: This module defines ONLY voice characteristics.
      No interview logic or behavior.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from .models import VoiceGender, VoiceStyle

logger = logging.getLogger(__name__)


class PersonaType(str, Enum):
    """Interviewer persona types."""

    PROFESSIONAL_HR = "professional_hr"
    FRIENDLY_HR = "friendly_hr"
    SENIOR_ENGINEER = "senior_engineer"
    TECH_LEAD = "tech_lead"
    ARCHITECT = "architect"
    ENGINEERING_MANAGER = "engineering_manager"


@dataclass
class PersonaVoiceProfile:
    """Voice profile for an interviewer persona."""

    persona_type: PersonaType
    display_name: str
    description: str
    
    # Voice characteristics
    voice_name: str
    gender: VoiceGender
    style: VoiceStyle
    rate: str  # Speaking rate (e.g., "+0%", "+10%", "-10%")
    pitch: str  # Pitch adjustment (e.g., "+0Hz", "+5Hz", "-5Hz")
    volume: str  # Volume level (e.g., "+0%", "+10%")
    
    # Persona metadata (for UI/documentation only)
    typical_interview_types: list[str]
    characteristics: list[str]

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "persona_type": self.persona_type.value,
            "display_name": self.display_name,
            "description": self.description,
            "voice": {
                "voice_name": self.voice_name,
                "gender": self.gender.value,
                "style": self.style.value,
                "rate": self.rate,
                "pitch": self.pitch,
                "volume": self.volume,
            },
            "typical_interview_types": self.typical_interview_types,
            "characteristics": self.characteristics,
        }


class VoicePersonaManager:
    """
    Manages interviewer voice personas.
    
    Provides predefined persona profiles with voice characteristics.
    Does NOT contain interview logic or behavior.
    """

    def __init__(self):
        self._personas = self._initialize_personas()

    def _initialize_personas(self) -> dict[PersonaType, PersonaVoiceProfile]:
        """Initialize predefined personas."""
        return {
            PersonaType.PROFESSIONAL_HR: PersonaVoiceProfile(
                persona_type=PersonaType.PROFESSIONAL_HR,
                display_name="Professional HR Interviewer",
                description="Formal, professional HR interviewer with clear articulation",
                voice_name="en-US-AriaNeural",
                gender=VoiceGender.FEMALE,
                style=VoiceStyle.PROFESSIONAL,
                rate="+0%",
                pitch="+0Hz",
                volume="+0%",
                typical_interview_types=["HR", "Behavioral"],
                characteristics=[
                    "Professional tone",
                    "Clear articulation",
                    "Moderate pace",
                    "Neutral pitch",
                ],
            ),
            PersonaType.FRIENDLY_HR: PersonaVoiceProfile(
                persona_type=PersonaType.FRIENDLY_HR,
                display_name="Friendly HR Interviewer",
                description="Warm, approachable HR interviewer with cheerful tone",
                voice_name="en-US-JennyNeural",
                gender=VoiceGender.FEMALE,
                style=VoiceStyle.FRIENDLY,
                rate="+5%",
                pitch="+2Hz",
                volume="+0%",
                typical_interview_types=["HR", "Behavioral"],
                characteristics=[
                    "Friendly tone",
                    "Warm delivery",
                    "Slightly faster pace",
                    "Slightly higher pitch",
                ],
            ),
            PersonaType.SENIOR_ENGINEER: PersonaVoiceProfile(
                persona_type=PersonaType.SENIOR_ENGINEER,
                display_name="Senior Engineer",
                description="Experienced technical interviewer with calm demeanor",
                voice_name="en-US-GuyNeural",
                gender=VoiceGender.MALE,
                style=VoiceStyle.PROFESSIONAL,
                rate="-5%",
                pitch="-2Hz",
                volume="+0%",
                typical_interview_types=["Technical", "Coding"],
                characteristics=[
                    "Calm and measured",
                    "Slightly slower pace",
                    "Lower pitch",
                    "Technical focus",
                ],
            ),
            PersonaType.TECH_LEAD: PersonaVoiceProfile(
                persona_type=PersonaType.TECH_LEAD,
                display_name="Tech Lead",
                description="Technical leader with confident, clear communication",
                voice_name="en-GB-RyanNeural",
                gender=VoiceGender.MALE,
                style=VoiceStyle.PROFESSIONAL,
                rate="+0%",
                pitch="+0Hz",
                volume="+5%",
                typical_interview_types=["Technical", "System Design"],
                characteristics=[
                    "Confident tone",
                    "Clear communication",
                    "Normal pace",
                    "Slightly louder volume",
                ],
            ),
            PersonaType.ARCHITECT: PersonaVoiceProfile(
                persona_type=PersonaType.ARCHITECT,
                display_name="Software Architect",
                description="Senior architect with authoritative, thoughtful presence",
                voice_name="en-GB-RyanNeural",
                gender=VoiceGender.MALE,
                style=VoiceStyle.SERIOUS,
                rate="-10%",
                pitch="-5Hz",
                volume="+0%",
                typical_interview_types=["System Design", "Architecture"],
                characteristics=[
                    "Authoritative tone",
                    "Thoughtful delivery",
                    "Slower pace",
                    "Lower pitch",
                ],
            ),
            PersonaType.ENGINEERING_MANAGER: PersonaVoiceProfile(
                persona_type=PersonaType.ENGINEERING_MANAGER,
                display_name="Engineering Manager",
                description="Experienced manager with balanced, empathetic approach",
                voice_name="en-GB-SoniaNeural",
                gender=VoiceGender.FEMALE,
                style=VoiceStyle.EMPATHETIC,
                rate="+0%",
                pitch="+0Hz",
                volume="+0%",
                typical_interview_types=["Behavioral", "Leadership"],
                characteristics=[
                    "Empathetic tone",
                    "Balanced delivery",
                    "Normal pace",
                    "Understanding presence",
                ],
            ),
        }

    def get_persona(self, persona_type: PersonaType) -> PersonaVoiceProfile:
        """
        Get persona profile by type.
        
        Args:
            persona_type: Persona type
        
        Returns:
            PersonaVoiceProfile
        
        Raises:
            ValueError: If persona not found
        """
        if persona_type not in self._personas:
            raise ValueError(f"Persona not found: {persona_type}")
        return self._personas[persona_type]

    def get_persona_by_name(self, name: str) -> PersonaVoiceProfile:
        """
        Get persona by string name.
        
        Args:
            name: Persona type name
        
        Returns:
            PersonaVoiceProfile
        """
        persona_type = PersonaType(name.lower())
        return self.get_persona(persona_type)

    def list_personas(self) -> list[PersonaVoiceProfile]:
        """Get list of all available personas."""
        return list(self._personas.values())

    def get_persona_for_interview_type(self, interview_type: str) -> PersonaVoiceProfile:
        """
        Get recommended persona for interview type.
        
        Args:
            interview_type: Interview type (hr, technical, behavioral, etc.)
        
        Returns:
            PersonaVoiceProfile (default: PROFESSIONAL_HR)
        """
        interview_type_lower = interview_type.lower()
        
        # Map interview types to personas
        persona_map = {
            "hr": PersonaType.FRIENDLY_HR,
            "behavioral": PersonaType.FRIENDLY_HR,
            "technical": PersonaType.SENIOR_ENGINEER,
            "coding": PersonaType.SENIOR_ENGINEER,
            "system_design": PersonaType.TECH_LEAD,
            "architecture": PersonaType.ARCHITECT,
            "leadership": PersonaType.ENGINEERING_MANAGER,
            "management": PersonaType.ENGINEERING_MANAGER,
        }
        
        persona_type = persona_map.get(interview_type_lower, PersonaType.PROFESSIONAL_HR)
        return self.get_persona(persona_type)

    def get_default_persona(self) -> PersonaVoiceProfile:
        """Get default persona (Professional HR)."""
        return self.get_persona(PersonaType.PROFESSIONAL_HR)


# Global persona manager singleton
_persona_manager: Optional[VoicePersonaManager] = None


def get_persona_manager() -> VoicePersonaManager:
    """Get global persona manager singleton."""
    global _persona_manager
    if _persona_manager is None:
        _persona_manager = VoicePersonaManager()
    return _persona_manager


def reset_persona_manager() -> None:
    """Reset persona manager (useful for testing)."""
    global _persona_manager
    _persona_manager = None
