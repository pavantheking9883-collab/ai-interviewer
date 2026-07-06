"""
Scoring Service Interface
"""

from abc import ABC, abstractmethod
from uuid import UUID

from app.application.dtos.score_dtos import (
    BatchScoreRequest,
    BatchScoreResponse,
    ScoreBreakdownResponse,
    ScoreResponse,
    ScoreStatisticsResponse,
)


class IScoringService(ABC):
    """
    Scoring service interface
    
    Handles answer scoring with multi-dimensional evaluation.
    """

    @abstractmethod
    async def score_answer(
        self, answer_id: UUID, user_id: UUID, force_rescore: bool = False
    ) -> ScoreResponse:
        """
        Score an answer on multiple dimensions
        
        Args:
            answer_id: Answer ID to score
            user_id: User ID (for authorization)
            force_rescore: Force re-scoring even if already scored
            
        Returns:
            ScoreResponse: Score information
            
        Raises:
            EntityNotFoundError: If answer not found
            BusinessRuleViolationError: If answer already scored and force_rescore=False
        """
        pass

    @abstractmethod
    async def batch_score_answers(
        self, request: BatchScoreRequest, user_id: UUID
    ) -> BatchScoreResponse:
        """
        Score multiple answers in batch
        
        Args:
            request: Batch score request with answer IDs
            user_id: User ID (for authorization)
            
        Returns:
            BatchScoreResponse: Batch scoring results with successes and failures
        """
        pass

    @abstractmethod
    async def get_score(self, score_id: UUID, user_id: UUID) -> ScoreResponse:
        """
        Get score by ID
        
        Args:
            score_id: Score ID
            user_id: User ID (for authorization)
            
        Returns:
            ScoreResponse: Score information
            
        Raises:
            EntityNotFoundError: If score not found
            BusinessRuleViolationError: If user doesn't own the score
        """
        pass

    @abstractmethod
    async def get_score_by_answer(
        self, answer_id: UUID, user_id: UUID
    ) -> ScoreResponse:
        """
        Get score for a specific answer
        
        Args:
            answer_id: Answer ID
            user_id: User ID (for authorization)
            
        Returns:
            ScoreResponse: Score information
            
        Raises:
            EntityNotFoundError: If score not found
        """
        pass

    @abstractmethod
    async def get_score_breakdown(
        self, score_id: UUID, user_id: UUID
    ) -> ScoreBreakdownResponse:
        """
        Get detailed score breakdown with justifications
        
        Args:
            score_id: Score ID
            user_id: User ID (for authorization)
            
        Returns:
            ScoreBreakdownResponse: Detailed score breakdown
            
        Raises:
            EntityNotFoundError: If score not found
        """
        pass

    @abstractmethod
    async def get_session_statistics(
        self, session_id: UUID, user_id: UUID
    ) -> ScoreStatisticsResponse:
        """
        Get score statistics for an interview session
        
        Args:
            session_id: Interview session ID
            user_id: User ID (for authorization)
            
        Returns:
            ScoreStatisticsResponse: Session score statistics
            
        Raises:
            EntityNotFoundError: If session not found
        """
        pass

    @abstractmethod
    async def get_user_statistics(self, user_id: UUID) -> ScoreStatisticsResponse:
        """
        Get score statistics for a user across all interviews
        
        Args:
            user_id: User ID
            
        Returns:
            ScoreStatisticsResponse: User score statistics
        """
        pass

    @abstractmethod
    async def rescore_answer(
        self, answer_id: UUID, user_id: UUID
    ) -> ScoreResponse:
        """
        Re-score an answer (admin function)
        
        Args:
            answer_id: Answer ID
            user_id: User ID (for authorization)
            
        Returns:
            ScoreResponse: New score information
            
        Raises:
            EntityNotFoundError: If answer not found
        """
        pass

    @abstractmethod
    async def delete_score(self, score_id: UUID, user_id: UUID) -> None:
        """
        Delete a score (admin function)
        
        Args:
            score_id: Score ID
            user_id: User ID (for authorization)
            
        Raises:
            EntityNotFoundError: If score not found
            BusinessRuleViolationError: If score is used in generated report
        """
        pass
