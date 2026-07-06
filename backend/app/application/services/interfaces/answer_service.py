"""
Answer Processing Service Interface
"""

from abc import ABC, abstractmethod
from uuid import UUID

from app.application.dtos.answer_dtos import (
    AnswerAnalysisResponse,
    AnswerListResponse,
    AnswerResponse,
    SubmitAnswerRequest,
)
from app.application.dtos.common import PaginationRequest


class IAnswerService(ABC):
    """
    Answer processing service interface
    
    Handles answer submission, storage, and orchestration with scoring.
    """

    @abstractmethod
    async def submit_answer(
        self, user_id: UUID, request: SubmitAnswerRequest
    ) -> AnswerResponse:
        """
        Submit answer to a question
        
        Args:
            user_id: User ID
            request: Answer submission request with text, audio, and metadata
            
        Returns:
            AnswerResponse: Submitted answer information
            
        Raises:
            EntityNotFoundError: If question not found
            BusinessRuleViolationError: If question already answered
            ValidationError: If validation fails
        """
        pass

    @abstractmethod
    async def get_answer(self, answer_id: UUID, user_id: UUID) -> AnswerResponse:
        """
        Get answer by ID
        
        Args:
            answer_id: Answer ID
            user_id: User ID (for authorization)
            
        Returns:
            AnswerResponse: Answer information
            
        Raises:
            EntityNotFoundError: If answer not found
            BusinessRuleViolationError: If user doesn't own the answer
        """
        pass

    @abstractmethod
    async def list_session_answers(
        self,
        session_id: UUID,
        user_id: UUID,
        pagination: PaginationRequest,
    ) -> AnswerListResponse:
        """
        List all answers for a session
        
        Args:
            session_id: Interview session ID
            user_id: User ID (for authorization)
            pagination: Pagination parameters
            
        Returns:
            AnswerListResponse: List of answers with pagination
            
        Raises:
            EntityNotFoundError: If session not found
        """
        pass

    @abstractmethod
    async def list_question_answers(
        self,
        question_id: UUID,
        user_id: UUID,
    ) -> AnswerListResponse:
        """
        List all answers for a question (typically just one)
        
        Args:
            question_id: Question ID
            user_id: User ID (for authorization)
            
        Returns:
            AnswerListResponse: List of answers
            
        Raises:
            EntityNotFoundError: If question not found
        """
        pass

    @abstractmethod
    async def analyze_answer(
        self, answer_id: UUID, user_id: UUID
    ) -> AnswerAnalysisResponse:
        """
        Analyze answer for key points and quality
        
        Args:
            answer_id: Answer ID
            user_id: User ID (for authorization)
            
        Returns:
            AnswerAnalysisResponse: Answer analysis result
            
        Raises:
            EntityNotFoundError: If answer not found
        """
        pass

    @abstractmethod
    async def trigger_scoring(self, answer_id: UUID, user_id: UUID) -> None:
        """
        Trigger answer scoring process
        
        Args:
            answer_id: Answer ID
            user_id: User ID (for authorization)
            
        Raises:
            EntityNotFoundError: If answer not found
            BusinessRuleViolationError: If answer already scored
        """
        pass

    @abstractmethod
    async def update_transcription(
        self, answer_id: UUID, user_id: UUID, corrected_text: str
    ) -> AnswerResponse:
        """
        Update answer transcription (manual correction)
        
        Args:
            answer_id: Answer ID
            user_id: User ID (for authorization)
            corrected_text: Corrected transcription text
            
        Returns:
            AnswerResponse: Updated answer information
            
        Raises:
            EntityNotFoundError: If answer not found
            BusinessRuleViolationError: If answer already scored
        """
        pass

    @abstractmethod
    async def delete_answer(self, answer_id: UUID, user_id: UUID) -> None:
        """
        Delete an answer (before scoring)
        
        Args:
            answer_id: Answer ID
            user_id: User ID (for authorization)
            
        Raises:
            EntityNotFoundError: If answer not found
            BusinessRuleViolationError: If answer already scored
        """
        pass
