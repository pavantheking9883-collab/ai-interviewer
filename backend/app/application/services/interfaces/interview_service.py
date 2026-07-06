"""
Interview Orchestration Service Interface
"""

from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from app.application.dtos.common import PaginationRequest
from app.application.dtos.interview_dtos import (
    InterviewContextResponse,
    InterviewListResponse,
    InterviewSessionResponse,
    InterviewStatisticsResponse,
    StartInterviewRequest,
)


class IInterviewService(ABC):
    """
    Interview orchestration service interface
    
    Handles interview session lifecycle management and orchestration.
    """

    @abstractmethod
    async def create_session(
        self, user_id: UUID, request: StartInterviewRequest
    ) -> InterviewSessionResponse:
        """
        Create a new interview session
        
        Args:
            user_id: User ID
            request: Interview start request with type and configuration
            
        Returns:
            InterviewSessionResponse: Created session information
            
        Raises:
            ValidationError: If validation fails
            BusinessRuleViolationError: If user has too many active sessions
        """
        pass

    @abstractmethod
    async def start_session(
        self, session_id: UUID, user_id: UUID
    ) -> InterviewSessionResponse:
        """
        Start an interview session
        
        Args:
            session_id: Session ID
            user_id: User ID (for authorization)
            
        Returns:
            InterviewSessionResponse: Updated session information
            
        Raises:
            EntityNotFoundError: If session not found
            InvalidStateTransitionError: If session cannot be started
            BusinessRuleViolationError: If user doesn't own the session
        """
        pass

    @abstractmethod
    async def pause_session(
        self, session_id: UUID, user_id: UUID, reason: str | None = None
    ) -> InterviewSessionResponse:
        """
        Pause an active interview session
        
        Args:
            session_id: Session ID
            user_id: User ID (for authorization)
            reason: Optional pause reason
            
        Returns:
            InterviewSessionResponse: Updated session information
            
        Raises:
            EntityNotFoundError: If session not found
            InvalidStateTransitionError: If session cannot be paused
        """
        pass

    @abstractmethod
    async def resume_session(
        self, session_id: UUID, user_id: UUID
    ) -> InterviewSessionResponse:
        """
        Resume a paused interview session
        
        Args:
            session_id: Session ID
            user_id: User ID (for authorization)
            
        Returns:
            InterviewSessionResponse: Updated session information
            
        Raises:
            EntityNotFoundError: If session not found
            InvalidStateTransitionError: If session cannot be resumed
        """
        pass

    @abstractmethod
    async def complete_session(
        self, session_id: UUID, user_id: UUID
    ) -> InterviewSessionResponse:
        """
        Complete an interview session
        
        Args:
            session_id: Session ID
            user_id: User ID (for authorization)
            
        Returns:
            InterviewSessionResponse: Updated session information
            
        Raises:
            EntityNotFoundError: If session not found
            InvalidStateTransitionError: If session cannot be completed
        """
        pass

    @abstractmethod
    async def cancel_session(
        self, session_id: UUID, user_id: UUID, reason: str | None = None
    ) -> InterviewSessionResponse:
        """
        Cancel an interview session
        
        Args:
            session_id: Session ID
            user_id: User ID (for authorization)
            reason: Optional cancellation reason
            
        Returns:
            InterviewSessionResponse: Updated session information
            
        Raises:
            EntityNotFoundError: If session not found
            InvalidStateTransitionError: If session cannot be cancelled
        """
        pass

    @abstractmethod
    async def get_session(
        self, session_id: UUID, user_id: UUID
    ) -> InterviewSessionResponse:
        """
        Get interview session by ID
        
        Args:
            session_id: Session ID
            user_id: User ID (for authorization)
            
        Returns:
            InterviewSessionResponse: Session information
            
        Raises:
            EntityNotFoundError: If session not found
            BusinessRuleViolationError: If user doesn't own the session
        """
        pass

    @abstractmethod
    async def get_session_context(
        self, session_id: UUID, user_id: UUID
    ) -> InterviewContextResponse:
        """
        Get interview session context
        
        Args:
            session_id: Session ID
            user_id: User ID (for authorization)
            
        Returns:
            InterviewContextResponse: Session context information
            
        Raises:
            EntityNotFoundError: If session not found
        """
        pass

    @abstractmethod
    async def list_user_sessions(
        self,
        user_id: UUID,
        pagination: PaginationRequest,
        status_filter: str | None = None,
        type_filter: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> InterviewListResponse:
        """
        List interview sessions for a user
        
        Args:
            user_id: User ID
            pagination: Pagination parameters
            status_filter: Optional status filter
            type_filter: Optional interview type filter
            date_from: Optional start date filter
            date_to: Optional end date filter
            
        Returns:
            InterviewListResponse: List of sessions with pagination
        """
        pass

    @abstractmethod
    async def get_user_statistics(self, user_id: UUID) -> InterviewStatisticsResponse:
        """
        Get user interview statistics
        
        Args:
            user_id: User ID
            
        Returns:
            InterviewStatisticsResponse: User interview statistics
        """
        pass

    @abstractmethod
    async def update_session_context(
        self, session_id: UUID, user_id: UUID, context_updates: dict[str, any]
    ) -> None:
        """
        Update interview session context
        
        Args:
            session_id: Session ID
            user_id: User ID (for authorization)
            context_updates: Context data to merge
            
        Raises:
            EntityNotFoundError: If session not found
            BusinessRuleViolationError: If session is not active
        """
        pass
