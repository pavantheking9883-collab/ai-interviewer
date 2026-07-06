"""
Resume Domain Events

Events related to resume uploads and processing.
"""
from dataclasses import dataclass, field
from uuid import UUID, uuid4

from app.domain.events.base import DomainEvent


@dataclass(frozen=True)
class ResumeUploaded(DomainEvent):
    """
    Event raised when a user uploads a resume.
    
    Attributes:
        resume_id: ID of the resume
        user_id: ID of the user
        filename: Original filename
        file_size_bytes: File size in bytes
        mime_type: File MIME type
    """
    resume_id: UUID = field(default_factory=uuid4)
    user_id: UUID = field(default_factory=uuid4)
    filename: str = ""
    file_size_bytes: int = 0
    mime_type: str = ""


@dataclass(frozen=True)
class ResumeParsingStarted(DomainEvent):
    """
    Event raised when resume parsing begins.
    
    Attributes:
        resume_id: ID of the resume
        user_id: ID of the user
        filename: Original filename
    """
    resume_id: UUID = field(default_factory=uuid4)
    user_id: UUID = field(default_factory=uuid4)
    filename: str = ""


@dataclass(frozen=True)
class ResumeParsingCompleted(DomainEvent):
    """
    Event raised when resume parsing completes successfully.
    
    Attributes:
        resume_id: ID of the resume
        user_id: ID of the user
        filename: Original filename
        skills_count: Number of skills extracted
        has_experience: Whether experience information was found
        has_education: Whether education information was found
    """
    resume_id: UUID = field(default_factory=uuid4)
    user_id: UUID = field(default_factory=uuid4)
    filename: str = ""
    skills_count: int = 0
    has_experience: bool = False
    has_education: bool = False


@dataclass(frozen=True)
class ResumeParsingFailed(DomainEvent):
    """
    Event raised when resume parsing fails.
    
    Attributes:
        resume_id: ID of the resume
        user_id: ID of the user
        filename: Original filename
        error: Error message
    """
    resume_id: UUID = field(default_factory=uuid4)
    user_id: UUID = field(default_factory=uuid4)
    filename: str = ""
    error: str = ""


@dataclass(frozen=True)
class ResumeMarkedAsPrimary(DomainEvent):
    """
    Event raised when a resume is marked as user's primary resume.
    
    Attributes:
        resume_id: ID of the resume
        user_id: ID of the user
        filename: Original filename
    """
    resume_id: UUID = field(default_factory=uuid4)
    user_id: UUID = field(default_factory=uuid4)
    filename: str = ""


@dataclass(frozen=True)
class ResumeDeleted(DomainEvent):
    """
    Event raised when a resume is deleted.
    
    Attributes:
        resume_id: ID of the resume
        user_id: ID of the user
        filename: Original filename
    """
    resume_id: UUID = field(default_factory=uuid4)
    user_id: UUID = field(default_factory=uuid4)
    filename: str = ""
