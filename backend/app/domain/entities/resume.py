"""
Resume Entity

Represents a user's resume with parsed content.
"""
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from app.domain.entities.base import Entity
from app.domain.value_objects import FileInfo


@dataclass
class Resume(Entity):
    """
    Resume domain entity.
    
    Represents a user's uploaded resume with file information and parsed content.
    
    Business Rules:
    - Resume must belong to a user
    - File info must be valid
    - Parsed content can be updated after processing
    - Resumes can be marked as primary for user
    """
    
    user_id: UUID
    file_info: FileInfo
    parsed_content: dict[str, Any] = field(default_factory=dict)
    is_primary: bool = False
    
    def __post_init__(self) -> None:
        """Validate resume on creation."""
        if not isinstance(self.file_info, FileInfo):
            raise TypeError(f"file_info must be FileInfo value object, got {type(self.file_info)}")
        
        if not isinstance(self.parsed_content, dict):
            raise TypeError(f"parsed_content must be dict, got {type(self.parsed_content)}")
    
    def update_parsed_content(self, content: dict[str, Any]) -> None:
        """
        Update parsed resume content.
        
        Args:
            content: New parsed content dictionary
            
        Raises:
            ValueError: If content is empty
        """
        if not isinstance(content, dict):
            raise TypeError(f"Content must be dict, got {type(content)}")
        
        if not content:
            raise ValueError("Parsed content cannot be empty")
        
        self.parsed_content = content
        self._mark_updated()
    
    def mark_as_primary(self) -> None:
        """Mark this resume as user's primary resume."""
        if not self.is_primary:
            self.is_primary = True
            self._mark_updated()
    
    def unmark_as_primary(self) -> None:
        """Remove primary status from this resume."""
        if self.is_primary:
            self.is_primary = False
            self._mark_updated()
    
    def get_skills(self) -> list[str]:
        """
        Extract skills from parsed content.
        
        Returns:
            List of skills, empty if not found
        """
        return self.parsed_content.get("skills", [])
    
    def get_experience_years(self) -> int | None:
        """
        Extract years of experience from parsed content.
        
        Returns:
            Years of experience or None if not found
        """
        return self.parsed_content.get("experience_years")
    
    def get_education(self) -> list[dict[str, Any]]:
        """
        Extract education information from parsed content.
        
        Returns:
            List of education entries, empty if not found
        """
        return self.parsed_content.get("education", [])
    
    def has_skill(self, skill: str) -> bool:
        """
        Check if resume mentions specific skill.
        
        Args:
            skill: Skill name to search for (case-insensitive)
            
        Returns:
            True if skill is found
        """
        skills = self.get_skills()
        skill_lower = skill.lower()
        return any(s.lower() == skill_lower for s in skills)
    
    @property
    def file_path(self) -> str:
        """Get file path from file info."""
        return self.file_info.path
    
    @property
    def file_size_mb(self) -> float:
        """Get file size in MB."""
        return self.file_info.size_mb
    
    def __str__(self) -> str:
        """Return string representation."""
        return f"Resume({self.file_info.original_filename})"
    
    def __repr__(self) -> str:
        """Return representation."""
        return (
            f"Resume(id={self.id}, user_id={self.user_id}, "
            f"filename={self.file_info.original_filename})"
        )
