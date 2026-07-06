"""
Application Service Interfaces

These interfaces define the contracts for application services.
They are independent of implementation details.
"""

from app.application.services.interfaces.answer_service import IAnswerService
from app.application.services.interfaces.auth_service import IAuthService
from app.application.services.interfaces.interview_service import IInterviewService
from app.application.services.interfaces.question_service import IQuestionService
from app.application.services.interfaces.report_service import IReportService
from app.application.services.interfaces.resume_service import IResumeService
from app.application.services.interfaces.scoring_service import IScoringService
from app.application.services.interfaces.user_service import IUserService

__all__ = [
    "IAuthService",
    "IUserService",
    "IResumeService",
    "IInterviewService",
    "IQuestionService",
    "IAnswerService",
    "IScoringService",
    "IReportService",
]
