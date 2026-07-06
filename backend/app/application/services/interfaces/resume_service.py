"""
Resume Service Interface
"""

from abc import ABC, abstractmethod
from uuid import UUID

from app.application.dtos.common import PaginationRequest
from app.application.dtos.resume_dtos import (
    ResumeListResponse,
    ResumeParsedDataResponse,
    ResumeParsingStatusResponse,
    ResumeResponse,
    UploadResumeRequest,
)


class IResumeService(ABC):
    """
    Resume service interface
    
    Handles resume upload, parsing, and management operations.
    """

    @abstractmethod
    async def upload_resume(
        self, user_id: UUID, request: UploadResumeRequest
    ) -> ResumeResponse:
        """
        Upload a new resume
        
        Args:
            user_id: User ID
            request: Resume upload request with file information
            
        Returns:
            ResumeResponse: Uploaded resume information
            
        Raises:
            ValidationError: If file validation fails
        """
        pass

    @abstractmethod
    async def get_resume(self, resume_id: UUID, user_id: UUID) -> ResumeResponse:
        """
        Get resume by ID
        
        Args:
            resume_id: Resume ID
            user_id: User ID (for authorization)
            
        Returns:
            ResumeResponse: Resume information
            
        Raises:
            EntityNotFoundError: If resume not found
            BusinessRuleViolationError: If user doesn't own the resume
        """
        pass

    @abstractmethod
    async def get_parsed_data(
        self, resume_id: UUID, user_id: UUID
    ) -> ResumeParsedDataResponse:
        """
        Get parsed resume data
        
        Args:
            resume_id: Resume ID
            user_id: User ID (for authorization)
            
        Returns:
            ResumeParsedDataResponse: Parsed resume data
            
        Raises:
            EntityNotFoundError: If resume not found
            BusinessRuleViolationError: If resume not yet parsed
        """
        pass

    @abstractmethod
    async def get_parsing_status(
        self, resume_id: UUID, user_id: UUID
    ) -> ResumeParsingStatusResponse:
        """
        Get resume parsing status
        
        Args:
            resume_id: Resume ID
            user_id: User ID (for authorization)
            
        Returns:
            ResumeParsingStatusResponse: Parsing status information
            
        Raises:
            EntityNotFoundError: If resume not found
        """
        pass

    @abstractmethod
    async def trigger_parsing(self, resume_id: UUID, user_id: UUID) -> None:
        """
        Trigger resume parsing
        
        Args:
            resume_id: Resume ID
            user_id: User ID (for authorization)
            
        Raises:
            EntityNotFoundError: If resume not found
            BusinessRuleViolationError: If parsing already in progress
        """
        pass

    @abstractmethod
    async def set_primary_resume(self, resume_id: UUID, user_id: UUID) -> ResumeResponse:
        """
        Set resume as primary
        
        Args:
            resume_id: Resume ID
            user_id: User ID (for authorization)
            
        Returns:
            ResumeResponse: Updated resume information
            
        Raises:
            EntityNotFoundError: If resume not found
            BusinessRuleViolationError: If user doesn't own the resume
        """
        pass

    @abstractmethod
    async def list_user_resumes(
        self, user_id: UUID, pagination: PaginationRequest
    ) -> ResumeListResponse:
        """
        List all resumes for a user
        
        Args:
            user_id: User ID
            pagination: Pagination parameters
            
        Returns:
            ResumeListResponse: List of resumes with pagination
        """
        pass

    @abstractmethod
    async def delete_resume(self, resume_id: UUID, user_id: UUID) -> None:
        """
        Delete a resume
        
        Args:
            resume_id: Resume ID
            user_id: User ID (for authorization)
            
        Raises:
            EntityNotFoundError: If resume not found
            BusinessRuleViolationError: If resume is being used in active interview
        """
        pass

    @abstractmethod
    async def get_primary_resume(self, user_id: UUID) -> ResumeResponse | None:
        """
        Get user's primary resume
        
        Args:
            user_id: User ID
            
        Returns:
            ResumeResponse | None: Primary resume or None if no primary resume set
        """
        pass
