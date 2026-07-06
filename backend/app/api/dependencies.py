"""
API-layer dependency injection.

Provides:
- JWT token extraction and validation
- Current user dependency
- Application services
"""

from typing import Annotated, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.application.services.implementations.auth_service import AuthService
from app.application.services.implementations.interview_service import InterviewService
from app.application.services.implementations.report_service import ReportService
from app.application.services.implementations.resume_service import ResumeService
from app.application.services.implementations.user_service import UserService
from app.config import Settings, get_settings
from app.infrastructure.repositories.user_repository import UserRepository
from app.shared.exceptions import AuthenticationError

# HTTP Bearer scheme
security = HTTPBearer(auto_error=False)


# =============================================================================
# Current User Dependency
# =============================================================================


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    settings: Settings = Depends(get_settings),
) -> dict:
    """
    Extract and validate JWT token from Authorization header.

    Returns the decoded token payload (user_id, email, etc.).
    Raises HTTPException 401 if token is invalid or missing.
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    # TODO: Implement JWT validation using settings.JWT_PUBLIC_KEY_PATH
    # For now, return a mock user for development
    # This will be replaced with real JWT validation in subsequent tasks

    try:
        # In production, decode JWT using PyJWT + RS256 public key
        # For now, mock validation
        if not token:
            raise AuthenticationError("Invalid token")

        # Extract user info from token (mock)
        # In production: user_id = jwt.decode(token, public_key, algorithms=["RS256"])["sub"]
        user_id = "mock-user-id"

        return {"user_id": user_id, "token": token}
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )


CurrentUserDep = Annotated[dict, Depends(get_current_user)]


# =============================================================================
# Optional Current User (for public endpoints)
# =============================================================================


async def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> Optional[dict]:
    """
    Extract and validate JWT token if present.

    Returns None if no token provided (public endpoint).
    Returns decoded token if valid.
    Raises 401 if token is invalid.
    """
    if not credentials:
        return None

    token = credentials.credentials

    try:
        # In production: decode JWT
        if not token:
            return None

        user_id = "mock-user-id"
        return {"user_id": user_id, "token": token}
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )


OptionalCurrentUserDep = Annotated[Optional[dict], Depends(get_optional_current_user)]


# =============================================================================
# Application Services
# =============================================================================


async def get_auth_service(
    user_repo: UserRepository = Depends(lambda: UserRepository()),
    settings: Settings = Depends(get_settings),
) -> AuthService:
    """Provide AuthService instance."""
    return AuthService(user_repo, settings)


async def get_user_service(
    user_repo: UserRepository = Depends(lambda: UserRepository()),
) -> UserService:
    """Provide UserService instance."""
    return UserService(user_repo)


async def get_resume_service(
    resume_repo=Depends(lambda: None),  # TODO: Implement Resume repository
) -> ResumeService:
    """Provide ResumeService instance."""
    return ResumeService(resume_repo)


async def get_interview_service(
    interview_repo=Depends(lambda: None),  # TODO: Implement Interview repository
) -> InterviewService:
    """Provide InterviewService instance."""
    return InterviewService(interview_repo)


async def get_report_service(
    report_repo=Depends(lambda: None),  # TODO: Implement Report repository
) -> ReportService:
    """Provide ReportService instance."""
    return ReportService(report_repo)


# Annotated type aliases for cleaner router signatures
AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
UserServiceDep = Annotated[UserService, Depends(get_user_service)]
ResumeServiceDep = Annotated[ResumeService, Depends(get_resume_service)]
InterviewServiceDep = Annotated[InterviewService, Depends(get_interview_service)]
ReportServiceDep = Annotated[ReportService, Depends(get_report_service)]
