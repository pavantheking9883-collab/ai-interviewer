"""
Dynamic Persona Selector

Intelligently selects and switches AI interviewer personas based on:
  - Interview type (technical, HR, behavioral, etc.)
  - Interview phase (introduction, deep-dive, conclusion)
  - Candidate performance
  - Topic transitions

Supported Personas:
  - Senior Engineer (technical depth)
  - Friendly HR (conversational, welcoming)
  - Tech Lead (mentoring, guidance)
  - Architect (system design, big picture)
  - Engineering Manager (leadership, team dynamics)
  - Principal Engineer (expert, advanced topics)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class PersonaType(str, Enum):
    """Supported interviewer personas."""
    
    SENIOR_ENGINEER = "senior_engineer"
    FRIENDLY_HR = "friendly_hr"
    TECH_LEAD = "tech_lead"
    ARCHITECT = "architect"
    ENGINEERING_MANAGER = "engineering_manager"
    PRINCIPAL_ENGINEER = "principal_engineer"


@dataclass
class PersonaProfile:
    """Configuration for interviewer persona."""
    
    persona_type: PersonaType
    display_name: str
    voice_id: str
    speaking_style: str
    depth_level: str  # surface, intermediate, deep, expert
    focus_areas: list[str]
    question_style: str
    followup_depth: int  # 1-5
    empathy_level: int  # 1-5
    enthusiasm_level: int  # 1-5
    technical_depth: int  # 1-5
    description: str


class PersonaSelector:
    """
    Intelligently selects and manages interviewer personas.
    """
    
    def __init__(self):
        """Initialize persona selector with profiles."""
        self._personas = self._initialize_personas()
        self._current_persona: Optional[PersonaType] = None
        logger.info("PersonaSelector initialized")
    
    def _initialize_personas(self) -> dict[PersonaType, PersonaProfile]:
        """Initialize persona profiles."""
        return {
            PersonaType.SENIOR_ENGINEER: PersonaProfile(
                persona_type=PersonaType.SENIOR_ENGINEER,
                display_name="Senior Engineer",
                voice_id="senior_engineer_v1",
                speaking_style="professional_mentoring",
                depth_level="deep",
                focus_areas=["algorithms", "design patterns", "architecture", "debugging"],
                question_style="probing_technical",
                followup_depth=4,
                empathy_level=3,
                enthusiasm_level=3,
                technical_depth=5,
                description="Experienced engineer focused on technical depth and problem-solving",
            ),
            PersonaType.FRIENDLY_HR: PersonaProfile(
                persona_type=PersonaType.FRIENDLY_HR,
                display_name="Friendly HR",
                voice_id="friendly_hr_v1",
                speaking_style="warm_conversational",
                depth_level="surface",
                focus_areas=["communication", "teamwork", "culture fit", "motivation"],
                question_style="open_ended_behavioral",
                followup_depth=2,
                empathy_level=5,
                enthusiasm_level=4,
                technical_depth=1,
                description="Approachable HR professional focused on cultural fit and soft skills",
            ),
            PersonaType.TECH_LEAD: PersonaProfile(
                persona_type=PersonaType.TECH_LEAD,
                display_name="Tech Lead",
                voice_id="tech_lead_v1",
                speaking_style="mentoring_guidance",
                depth_level="intermediate",
                focus_areas=["project management", "system design", "team leadership", "technical decisions"],
                question_style="scenario_based",
                followup_depth=3,
                empathy_level=4,
                enthusiasm_level=4,
                technical_depth=4,
                description="Technical leader focused on practical problem-solving and team dynamics",
            ),
            PersonaType.ARCHITECT: PersonaProfile(
                persona_type=PersonaType.ARCHITECT,
                display_name="Solutions Architect",
                voice_id="architect_v1",
                speaking_style="analytical_strategic",
                depth_level="expert",
                focus_areas=["system design", "scalability", "reliability", "trade-offs"],
                question_style="complex_scenario",
                followup_depth=5,
                empathy_level=2,
                enthusiasm_level=3,
                technical_depth=5,
                description="Expert architect focusing on large-scale system design and trade-offs",
            ),
            PersonaType.ENGINEERING_MANAGER: PersonaProfile(
                persona_type=PersonaType.ENGINEERING_MANAGER,
                display_name="Engineering Manager",
                voice_id="eng_manager_v1",
                speaking_style="leadership_oriented",
                depth_level="intermediate",
                focus_areas=["team management", "career growth", "communication", "collaboration"],
                question_style="behavioral_situational",
                followup_depth=3,
                empathy_level=4,
                enthusiasm_level=3,
                technical_depth=3,
                description="Manager focused on leadership qualities and team dynamics",
            ),
            PersonaType.PRINCIPAL_ENGINEER: PersonaProfile(
                persona_type=PersonaType.PRINCIPAL_ENGINEER,
                display_name="Principal Engineer",
                voice_id="principal_v1",
                speaking_style="expert_authoritative",
                depth_level="expert",
                focus_areas=["advanced algorithms", "research", "innovation", "strategic decisions"],
                question_style="research_advanced",
                followup_depth=5,
                empathy_level=2,
                enthusiasm_level=4,
                technical_depth=5,
                description="Principal engineer focused on advanced topics and innovation",
            ),
        }
    
    def select_persona(
        self,
        interview_type: str,
        difficulty_level: Optional[str] = None,
        candidate_seniority: Optional[str] = None,
    ) -> PersonaProfile:
        """
        Select appropriate persona for interview.
        
        Args:
            interview_type: Type of interview (technical, hr, behavioral, etc.)
            difficulty_level: Optional difficulty (easy, medium, hard, expert)
            candidate_seniority: Optional candidate level (junior, mid, senior, lead)
        
        Returns:
            Selected PersonaProfile
        """
        interview_type_lower = interview_type.lower()
        
        # Interview type-based selection
        if interview_type_lower in ['technical', 'coding', 'algorithms']:
            persona = self._select_technical_persona(difficulty_level, candidate_seniority)
        
        elif interview_type_lower in ['hr', 'behavioral']:
            persona = PersonaType.FRIENDLY_HR
        
        elif interview_type_lower in ['system_design', 'architecture']:
            if difficulty_level in ['expert', 'lead']:
                persona = PersonaType.PRINCIPAL_ENGINEER
            else:
                persona = PersonaType.ARCHITECT
        
        elif interview_type_lower in ['leadership', 'management']:
            persona = PersonaType.ENGINEERING_MANAGER
        
        else:
            persona = PersonaType.SENIOR_ENGINEER
        
        profile = self._personas[persona]
        self._current_persona = persona
        
        logger.info(
            f"Selected persona: {profile.display_name} "
            f"(interview_type={interview_type}, difficulty={difficulty_level})"
        )
        
        return profile
    
    def _select_technical_persona(
        self,
        difficulty_level: Optional[str],
        candidate_seniority: Optional[str],
    ) -> PersonaType:
        """Select persona for technical interviews."""
        if difficulty_level and difficulty_level.lower() == 'expert':
            return PersonaType.PRINCIPAL_ENGINEER
        
        if candidate_seniority and candidate_seniority.lower() in ['senior', 'lead']:
            return PersonaType.ARCHITECT
        
        return PersonaType.SENIOR_ENGINEER
    
    async def switch_persona(self, new_interview_type: str) -> PersonaProfile:
        """
        Switch to different persona (topic transition).
        
        Args:
            new_interview_type: New interview type
        
        Returns:
            New PersonaProfile
        """
        new_profile = self.select_persona(new_interview_type)
        
        logger.info(
            f"Persona switched from {self._current_persona.value if self._current_persona else 'none'} "
            f"to {new_profile.persona_type.value}"
        )
        
        return new_profile
    
    def get_current_persona(self) -> Optional[PersonaProfile]:
        """Get currently selected persona."""
        if self._current_persona:
            return self._personas[self._current_persona]
        return None
    
    def get_persona(self, persona_type: PersonaType) -> PersonaProfile:
        """Get persona by type."""
        return self._personas[persona_type]
    
    def list_personas(self) -> list[PersonaProfile]:
        """List all available personas."""
        return list(self._personas.values())


# Global selector singleton
_persona_selector: Optional[PersonaSelector] = None


def get_persona_selector() -> PersonaSelector:
    """Get global persona selector singleton."""
    global _persona_selector
    if _persona_selector is None:
        _persona_selector = PersonaSelector()
    return _persona_selector
