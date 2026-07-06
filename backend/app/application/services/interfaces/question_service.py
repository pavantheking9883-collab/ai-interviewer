"""
Question Generation Service Interface
"""

from abc import ABC, abstractmethod
from uuid import UUID

from app.application.dtos.common import PaginationRequest
from app.application.dtos.question_dtos import (
    QuestionContextResponse,
    QuestionListResponse,
    QuestionResponse,
)


class IQuestionService(ABC):
    """
    Question generation service interface
    
    Handles question generation and management with adaptive logic.
    """

    @abstractmethod
    async def generate_opening_question(
        self, session_id: UUID, user_id: UUID
    ) -> QuestionResponse:
        """
        Generate opening question for interview session
        
        Args:
            session_id: Interview session ID
            user_id: User ID (for authorization)
            
        Returns:
            QuestionResponse: Generated opening question
            
        Raises:
            EntityNotFoundError: If session not found
            BusinessRuleViolationError: If session already has opening question
        """
        pass

    @abstractmethod
    async def generate_next_question(
        self,
        session_id: UUID,
        user_id: UUID,
        previous_answer_id: UUID | None = None,
    ) -> QuestionResponse:
        """
        Generate next question based on interview context
        
        Args:
            session_id: Interview session ID
            user_id: User ID (for authorization)
            previous_answer_id: Previous answer ID (for follow-up questions)
            
        Returns:
            QuestionResponse: Generated question
            
        Raises:
            EntityNotFoundError: If session not found
            BusinessRuleViolationError: If session is not active
        """
        pass

    @abstractmethod
    async def generate_follow_up_question(
        self,
        session_id: UUID,
        answer_id: UUID,
        user_id: UUID,
    ) -> QuestionResponse:
        """
        Generate follow-up question based on previous answer
        
        Args:
            session_id: Interview session ID
            answer_id: Answer ID to follow up on
            user_id: User ID (for authorization)
            
        Returns:
            QuestionResponse: Generated follow-up question
            
        Raises:
            EntityNotFoundError: If session or answer not found
            BusinessRuleViolationError: If answer score is too low for follow-up
        """
        pass

    @abstractmethod
    async def generate_clarification_question(
        self,
        session_id: UUID,
        answer_id: UUID,
        user_id: UUID,
    ) -> QuestionResponse:
        """
        Generate clarification question for unclear answer
        
        Args:
            session_id: Interview session ID
            answer_id: Answer ID requiring clarification
            user_id: User ID (for authorization)
            
        Returns:
            QuestionResponse: Generated clarification question
            
        Raises:
            EntityNotFoundError: If session or answer not found
        """
        pass

    @abstractmethod
    async def generate_closing_question(
        self, session_id: UUID, user_id: UUID
    ) -> QuestionResponse:
        """
        Generate closing question for interview session
        
        Args:
            session_id: Interview session ID
            user_id: User ID (for authorization)
            
        Returns:
            QuestionResponse: Generated closing question
            
        Raises:
            EntityNotFoundError: If session not found
            BusinessRuleViolationError: If session doesn't have enough questions yet
        """
        pass

    @abstractmethod
    async def get_question(
        self, question_id: UUID, user_id: UUID
    ) -> QuestionResponse:
        """
        Get question by ID
        
        Args:
            question_id: Question ID
            user_id: User ID (for authorization)
            
        Returns:
            QuestionResponse: Question information
            
        Raises:
            EntityNotFoundError: If question not found
            BusinessRuleViolationError: If user doesn't own the session
        """
        pass

    @abstractmethod
    async def get_question_context(
        self, question_id: UUID, user_id: UUID
    ) -> QuestionContextResponse:
        """
        Get question context and metadata
        
        Args:
            question_id: Question ID
            user_id: User ID (for authorization)
            
        Returns:
            QuestionContextResponse: Question context information
            
        Raises:
            EntityNotFoundError: If question not found
        """
        pass

    @abstractmethod
    async def list_session_questions(
        self,
        session_id: UUID,
        user_id: UUID,
        pagination: PaginationRequest,
    ) -> QuestionListResponse:
        """
        List all questions for a session
        
        Args:
            session_id: Interview session ID
            user_id: User ID (for authorization)
            pagination: Pagination parameters
            
        Returns:
            QuestionListResponse: List of questions with pagination
            
        Raises:
            EntityNotFoundError: If session not found
        """
        pass

    @abstractmethod
    async def adjust_difficulty(
        self, session_id: UUID, user_id: UUID, target_difficulty: str
    ) -> None:
        """
        Adjust question difficulty for remaining questions
        
        Args:
            session_id: Interview session ID
            user_id: User ID (for authorization)
            target_difficulty: Target difficulty level (easy/medium/hard)
            
        Raises:
            EntityNotFoundError: If session not found
            ValidationError: If invalid difficulty level
        """
        pass
