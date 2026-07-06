"""
Interviews Router.

Endpoints:
- POST /api/v1/interviews - Create interview
- GET /api/v1/interviews/{interview_id} - Get interview
- GET /api/v1/interviews - List interviews (paginated)
- DELETE /api/v1/interviews/{interview_id} - Delete interview
"""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.dependencies import (
    CurrentUserDep,
    InterviewServiceDep,
)
from app.api.v1.schemas import (
    APIResponse,
    CreateInterviewRequest,
    InterviewListResponse,
    InterviewResponse,
    PaginatedResponse,
    PaginationParams,
)

router = APIRouter(prefix="/interviews", tags=["Interviews"])


@router.post(
    "/",
    response_model=APIResponse[InterviewResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create interview",
    description="Create a new interview session",
    responses={
        201: {"description": "Interview created successfully"},
        400: {"description": "Validation error"},
        401: {"description": "Not authenticated"},
        500: {"description": "Internal server error"},
    },
)
async def create_interview(
    current_user: CurrentUserDep,
    request: CreateInterviewRequest,
    interview_service: InterviewServiceDep = Depends(),
) -> APIResponse[InterviewResponse]:
    """
    Create interview.

    Create a new interview session with specified type and parameters.

    Request body:
    - title: Interview title
    - interview_type: Type (technical, behavioral, hr)
    - difficulty: (optional) Difficulty level (easy, medium, hard)
    - job_description: (optional) Job description text
    - resume_id: (optional) Resume ID to use

    Returns:
    - Interview object with id, status, timestamps
    """
    user_id = current_user.get("user_id")

    # TODO: Call interview service to create interview
    # For now, return mock response
    interview_response = InterviewResponse(
        id="mock-interview-id",
        user_id=user_id,
        title=request.title,
        interview_type=request.interview_type,
        difficulty=request.difficulty,
        status="draft",
        created_at="2026-07-06T12:00:00Z",
        updated_at="2026-07-06T12:00:00Z",
    )

    return APIResponse(
        success=True,
        message="Interview created successfully",
        data=interview_response,
    )


@router.get(
    "/{interview_id}",
    response_model=APIResponse[InterviewResponse],
    status_code=status.HTTP_200_OK,
    summary="Get interview",
    description="Get interview details",
    responses={
        200: {"description": "Interview retrieved successfully"},
        401: {"description": "Not authenticated"},
        404: {"description": "Interview not found"},
        500: {"description": "Internal server error"},
    },
)
async def get_interview(
    interview_id: str,
    current_user: CurrentUserDep,
    interview_service: InterviewServiceDep = Depends(),
) -> APIResponse[InterviewResponse]:
    """
    Get interview.

    Returns interview details including status and metadata.

    Path params:
    - interview_id: Interview ID

    Returns:
    - Interview object with full details
    """
    user_id = current_user.get("user_id")

    # TODO: Call interview service to get interview
    # For now, return mock response
    interview_response = InterviewResponse(
        id=interview_id,
        user_id=user_id,
        title="Python Backend Developer",
        interview_type="technical",
        difficulty="medium",
        status="draft",
        created_at="2026-07-06T12:00:00Z",
        updated_at="2026-07-06T12:00:00Z",
    )

    return APIResponse(
        success=True,
        message="Interview retrieved successfully",
        data=interview_response,
    )


@router.get(
    "/",
    response_model=APIResponse[PaginatedResponse[InterviewListResponse]],
    status_code=status.HTTP_200_OK,
    summary="List interviews",
    description="Get paginated list of user's interviews",
    responses={
        200: {"description": "Interviews retrieved successfully"},
        401: {"description": "Not authenticated"},
        500: {"description": "Internal server error"},
    },
)
async def list_interviews(
    current_user: CurrentUserDep,
    pagination: Annotated[PaginationParams, Depends()],
    interview_service: InterviewServiceDep = Depends(),
) -> APIResponse[PaginatedResponse[InterviewListResponse]]:
    """
    List interviews.

    Returns paginated list of user's interviews.

    Query params:
    - page: Page number (default 1)
    - limit: Items per page (default 10, max 100)
    - sort_by: Sort field (default created_at)
    - sort_order: asc or desc (default desc)

    Returns:
    - Paginated list of interview objects (summary only)
    """
    user_id = current_user.get("user_id")

    # TODO: Call interview service to list interviews
    # For now, return mock response
    paginated_response = PaginatedResponse(
        items=[],
        total=0,
        page=pagination.page,
        limit=pagination.limit,
        pages=0,
    )

    return APIResponse(
        success=True,
        message="Interviews retrieved successfully",
        data=paginated_response,
    )


@router.delete(
    "/{interview_id}",
    response_model=APIResponse[None],
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete interview",
    description="Delete an interview",
    responses={
        204: {"description": "Interview deleted successfully"},
        400: {"description": "Cannot delete (e.g., interview in progress)"},
        401: {"description": "Not authenticated"},
        404: {"description": "Interview not found"},
        500: {"description": "Internal server error"},
    },
)
async def delete_interview(
    interview_id: str,
    current_user: CurrentUserDep,
    interview_service: InterviewServiceDep = Depends(),
) -> None:
    """
    Delete interview.

    Permanently deletes the interview and all associated data.
    Cannot delete interviews that are in progress.

    Path params:
    - interview_id: Interview ID

    Returns:
    - 204 No Content on success
    """
    user_id = current_user.get("user_id")

    # TODO: Call interview service to delete interview

    return None
