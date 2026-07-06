"""
Data Transfer Objects (DTOs)

DTOs are used to transfer data between layers.
They use Pydantic for validation and serialization.

Structure:
- auth_dtos.py - Authentication requests/responses
- user_dtos.py - User profile requests/responses
- resume_dtos.py - Resume upload/management requests/responses
- interview_dtos.py - Interview session requests/responses
- question_dtos.py - Question requests/responses
- answer_dtos.py - Answer submission requests/responses
- score_dtos.py - Scoring requests/responses
- report_dtos.py - Report generation requests/responses
- common.py - Common/shared DTOs
"""

# Common DTOs
from app.application.dtos.common import (
    BaseResponse,
    ErrorDetail,
    ErrorResponse,
    PaginationRequest,
    PaginationResponse,
    SuccessResponse,
)

# Auth DTOs
from app.application.dtos.auth_dtos import (
    AuthUserResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    VerifyEmailRequest,
)

# User DTOs
from app.application.dtos.user_dtos import (
    DeactivateAccountRequest,
    UpdateProfileRequest,
    UserListResponse,
    UserProfileResponse,
)

# Resume DTOs
from app.application.dtos.resume_dtos import (
    DeleteResumeRequest,
    ResumeListResponse,
    ResumeParsedDataResponse,
    ResumeParsingStatusResponse,
    ResumeResponse,
    SetPrimaryResumeRequest,
    UploadResumeRequest,
)

# Interview DTOs
from app.application.dtos.interview_dtos import (
    CancelInterviewRequest,
    CompleteInterviewRequest,
    InterviewContextResponse,
    InterviewListResponse,
    InterviewSessionResponse,
    InterviewStatisticsResponse,
    PauseInterviewRequest,
    ResumeInterviewRequest,
    StartInterviewRequest,
)

# Question DTOs
from app.application.dtos.question_dtos import (
    GenerateQuestionRequest,
    QuestionContextResponse,
    QuestionListResponse,
    QuestionResponse,
)

# Answer DTOs
from app.application.dtos.answer_dtos import (
    AnswerAnalysisRequest,
    AnswerAnalysisResponse,
    AnswerListResponse,
    AnswerResponse,
    SubmitAnswerRequest,
)

# Score DTOs
from app.application.dtos.score_dtos import (
    BatchScoreRequest,
    BatchScoreResponse,
    ScoreAnswerRequest,
    ScoreBreakdownResponse,
    ScoreResponse,
    ScoreStatisticsResponse,
)

# Report DTOs
from app.application.dtos.report_dtos import (
    CompareReportsRequest,
    CompareReportsResponse,
    DetailedReportResponse,
    ExportReportRequest,
    ExportReportResponse,
    GenerateReportRequest,
    ReportListResponse,
    ReportResponse,
    ReportSummaryResponse,
)

__all__ = [
    # Common
    "BaseResponse",
    "ErrorDetail",
    "ErrorResponse",
    "PaginationRequest",
    "PaginationResponse",
    "SuccessResponse",
    # Auth
    "AuthUserResponse",
    "ChangePasswordRequest",
    "ForgotPasswordRequest",
    "LoginRequest",
    "RefreshTokenRequest",
    "RegisterRequest",
    "ResetPasswordRequest",
    "TokenResponse",
    "VerifyEmailRequest",
    # User
    "DeactivateAccountRequest",
    "UpdateProfileRequest",
    "UserListResponse",
    "UserProfileResponse",
    # Resume
    "DeleteResumeRequest",
    "ResumeListResponse",
    "ResumeParsedDataResponse",
    "ResumeParsingStatusResponse",
    "ResumeResponse",
    "SetPrimaryResumeRequest",
    "UploadResumeRequest",
    # Interview
    "CancelInterviewRequest",
    "CompleteInterviewRequest",
    "InterviewContextResponse",
    "InterviewListResponse",
    "InterviewSessionResponse",
    "InterviewStatisticsResponse",
    "PauseInterviewRequest",
    "ResumeInterviewRequest",
    "StartInterviewRequest",
    # Question
    "GenerateQuestionRequest",
    "QuestionContextResponse",
    "QuestionListResponse",
    "QuestionResponse",
    # Answer
    "AnswerAnalysisRequest",
    "AnswerAnalysisResponse",
    "AnswerListResponse",
    "AnswerResponse",
    "SubmitAnswerRequest",
    # Score
    "BatchScoreRequest",
    "BatchScoreResponse",
    "ScoreAnswerRequest",
    "ScoreBreakdownResponse",
    "ScoreResponse",
    "ScoreStatisticsResponse",
    # Report
    "CompareReportsRequest",
    "CompareReportsResponse",
    "DetailedReportResponse",
    "ExportReportRequest",
    "ExportReportResponse",
    "GenerateReportRequest",
    "ReportListResponse",
    "ReportResponse",
    "ReportSummaryResponse",
]
