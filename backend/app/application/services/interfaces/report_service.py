"""
Report Generation Service Interface
"""

from abc import ABC, abstractmethod
from uuid import UUID

from app.application.dtos.common import PaginationRequest
from app.application.dtos.report_dtos import (
    CompareReportsRequest,
    CompareReportsResponse,
    DetailedReportResponse,
    ExportReportResponse,
    GenerateReportRequest,
    ReportListResponse,
    ReportResponse,
    ReportSummaryResponse,
)


class IReportService(ABC):
    """
    Report generation service interface
    
    Handles interview report generation with comprehensive feedback.
    """

    @abstractmethod
    async def generate_report(
        self, user_id: UUID, request: GenerateReportRequest
    ) -> ReportResponse:
        """
        Generate interview report for a session
        
        Args:
            user_id: User ID
            request: Report generation request with session ID and options
            
        Returns:
            ReportResponse: Generated report information
            
        Raises:
            EntityNotFoundError: If session not found
            BusinessRuleViolationError: If session not completed or already has report
        """
        pass

    @abstractmethod
    async def get_report(self, report_id: UUID, user_id: UUID) -> ReportResponse:
        """
        Get report by ID
        
        Args:
            report_id: Report ID
            user_id: User ID (for authorization)
            
        Returns:
            ReportResponse: Report information
            
        Raises:
            EntityNotFoundError: If report not found
            BusinessRuleViolationError: If user doesn't own the report
        """
        pass

    @abstractmethod
    async def get_detailed_report(
        self, report_id: UUID, user_id: UUID
    ) -> DetailedReportResponse:
        """
        Get detailed report with question-by-question analysis
        
        Args:
            report_id: Report ID
            user_id: User ID (for authorization)
            
        Returns:
            DetailedReportResponse: Detailed report with full analysis
            
        Raises:
            EntityNotFoundError: If report not found
        """
        pass

    @abstractmethod
    async def get_report_by_session(
        self, session_id: UUID, user_id: UUID
    ) -> ReportResponse:
        """
        Get report for a specific session
        
        Args:
            session_id: Interview session ID
            user_id: User ID (for authorization)
            
        Returns:
            ReportResponse: Report information
            
        Raises:
            EntityNotFoundError: If report not found
        """
        pass

    @abstractmethod
    async def list_user_reports(
        self,
        user_id: UUID,
        pagination: PaginationRequest,
    ) -> ReportListResponse:
        """
        List all reports for a user
        
        Args:
            user_id: User ID
            pagination: Pagination parameters
            
        Returns:
            ReportListResponse: List of reports with pagination
        """
        pass

    @abstractmethod
    async def get_report_summary(self, user_id: UUID) -> ReportSummaryResponse:
        """
        Get report summary for dashboard
        
        Args:
            user_id: User ID
            
        Returns:
            ReportSummaryResponse: Summary with trends and statistics
        """
        pass

    @abstractmethod
    async def compare_reports(
        self, user_id: UUID, request: CompareReportsRequest
    ) -> CompareReportsResponse:
        """
        Compare multiple reports to track progress
        
        Args:
            user_id: User ID
            request: Compare reports request with report IDs
            
        Returns:
            CompareReportsResponse: Comparison analysis
            
        Raises:
            EntityNotFoundError: If any report not found
            ValidationError: If reports belong to different users
        """
        pass

    @abstractmethod
    async def export_report(
        self, report_id: UUID, user_id: UUID, format: str = "pdf"
    ) -> ExportReportResponse:
        """
        Export report in specified format
        
        Args:
            report_id: Report ID
            user_id: User ID (for authorization)
            format: Export format (pdf/json/markdown)
            
        Returns:
            ExportReportResponse: Export information with download URL
            
        Raises:
            EntityNotFoundError: If report not found
            ValidationError: If invalid format specified
        """
        pass

    @abstractmethod
    async def delete_report(self, report_id: UUID, user_id: UUID) -> None:
        """
        Delete a report
        
        Args:
            report_id: Report ID
            user_id: User ID (for authorization)
            
        Raises:
            EntityNotFoundError: If report not found
            BusinessRuleViolationError: If user doesn't own the report
        """
        pass

    @abstractmethod
    async def regenerate_report(
        self, session_id: UUID, user_id: UUID
    ) -> ReportResponse:
        """
        Regenerate report for a session (replaces existing)
        
        Args:
            session_id: Interview session ID
            user_id: User ID (for authorization)
            
        Returns:
            ReportResponse: New report information
            
        Raises:
            EntityNotFoundError: If session not found
            BusinessRuleViolationError: If session not completed
        """
        pass
