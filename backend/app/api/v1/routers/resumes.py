"""
Resumes Router.

Endpoints:
- POST /api/v1/resumes - Upload resume
- GET /api/v1/resumes/{resume_id} - Get resume
- PUT /api/v1/resumes/{resume_id} - Update resume metadata
- DELETE /api/v1/resumes/{resume_id} - Delete resume
- GET /api/v1/resumes - List user resumes (paginated)
"""

from typing import Annotated

from fastapi import APIRouter, Depends, File, UploadFile, status

from app.api.dependencies import (
    CurrentUserDep,
    ResumeServiceDep,
)
from app.api.v1.schemas import (
    APIResponse,
    PaginatedResponse,
    PaginationParams,
    ResumeResponse,
    UpdateResumeRequest,
)
from app.config import Settings, get_settings

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.post(
    "/",
    response_model=APIResponse[ResumeResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Upload resume",
    description="Upload a resume file (PDF or DOCX)",
    responses={
        201: {"description": "Resume uploaded successfully"},
        400: {"description": "Invalid file type or size"},
        401: {"description": "Not authenticated"},
        500: {"description": "Internal server error"},
    },
)
async def upload_resume(
    current_user: CurrentUserDep,
    file: UploadFile = File(..., description="Resume file (PDF or DOCX)"),
    resume_service: ResumeServiceDep = Depends(),
    settings: Settings = Depends(get_settings),
) -> APIResponse[ResumeResponse]:
    """
    Upload resume.

    Accepts PDF or DOCX files up to configured maximum size.
    File content is validated before storage.

    Request:
    - file: multipart file upload (PDF or DOCX)

    Returns:
    - Resume object with file metadata
    """
    user_id = current_user.get("user_id")

    # Validate file type
    allowed_types = {"application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
    if file.content_type not in allowed_types:
        raise ValueError(f"Invalid file type. Allowed: PDF, DOCX")

    # Read file content
    content = await file.read()

    # Validate file size
    max_size_bytes = settings.MAX_RESUME_SIZE_MB * 1024 * 1024
    if len(content) > max_size_bytes:
        raise ValueError(f"File too large. Maximum: {settings.MAX_RESUME_SIZE_MB}MB")

    # TODO: Call resume service to store file and extract metadata
    # For now, return mock response
    resume_response = ResumeResponse(
        id="mock-resume-id",
        user_id=user_id,
        file_name=file.filename or "resume",
        file_size=len(content),
        content_type=file.content_type or "application/pdf",
        parsed_data=None,
        created_at="2026-07-06T12:00:00Z",
        updated_at="2026-07-06T12:00:00Z",
    )

    return APIResponse(
        success=True,
        message="Resume uploaded successfully",
        data=resume_response,
    )


@router.get(
    "/{resume_id}",
    response_model=APIResponse[ResumeResponse],
    status_code=status.HTTP_200_OK,
    summary="Get resume",
    description="Get resume metadata and parsed data",
    responses={
        200: {"description": "Resume retrieved successfully"},
        401: {"description": "Not authenticated"},
        404: {"description": "Resume not found"},
        500: {"description": "Internal server error"},
    },
)
async def get_resume(
    resume_id: str,
    current_user: CurrentUserDep,
    resume_service: ResumeServiceDep = Depends(),
) -> APIResponse[ResumeResponse]:
    """
    Get resume.

    Returns resume metadata and parsed data (skills, experience, etc.).

    Path params:
    - resume_id: Resume ID

    Returns:
    - Resume object with metadata and parsed content
    """
    user_id = current_user.get("user_id")

    # TODO: Call resume service to get resume
    # For now, return mock response
    resume_response = ResumeResponse(
        id=resume_id,
        user_id=user_id,
        file_name="resume.pdf",
        file_size=102400,
        content_type="application/pdf",
        parsed_data=None,
        created_at="2026-07-06T12:00:00Z",
        updated_at="2026-07-06T12:00:00Z",
    )

    return APIResponse(
        success=True,
        message="Resume retrieved successfully",
        data=resume_response,
    )


@router.put(
    "/{resume_id}",
    response_model=APIResponse[ResumeResponse],
    status_code=status.HTTP_200_OK,
    summary="Update resume",
    description="Update resume metadata",
    responses={
        200: {"description": "Resume updated successfully"},
        400: {"description": "Validation error"},
        401: {"description": "Not authenticated"},
        404: {"description": "Resume not found"},
        500: {"description": "Internal server error"},
    },
)
async def update_resume(
    resume_id: str,
    request: UpdateResumeRequest,
    current_user: CurrentUserDep,
    resume_service: ResumeServiceDep = Depends(),
) -> APIResponse[ResumeResponse]:
    """
    Update resume.

    Update metadata such as file name.

    Path params:
    - resume_id: Resume ID

    Request body:
    - file_name: (optional) New file name

    Returns:
    - Updated resume object
    """
    user_id = current_user.get("user_id")

    # TODO: Call resume service to update resume
    # For now, return mock response
    resume_response = ResumeResponse(
        id=resume_id,
        user_id=user_id,
        file_name=request.file_name or "resume.pdf",
        file_size=102400,
        content_type="application/pdf",
        parsed_data=None,
        created_at="2026-07-06T12:00:00Z",
        updated_at="2026-07-06T12:00:00Z",
    )

    return APIResponse(
        success=True,
        message="Resume updated successfully",
        data=resume_response,
    )


@router.delete(
    "/{resume_id}",
    response_model=APIResponse[None],
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete resume",
    description="Delete a resume",
    responses={
        204: {"description": "Resume deleted successfully"},
        401: {"description": "Not authenticated"},
        404: {"description": "Resume not found"},
        500: {"description": "Internal server error"},
    },
)
async def delete_resume(
    resume_id: str,
    current_user: CurrentUserDep,
    resume_service: ResumeServiceDep = Depends(),
) -> None:
    """
    Delete resume.

    Permanently deletes the resume file and metadata.

    Path params:
    - resume_id: Resume ID

    Returns:
    - 204 No Content on success
    """
    user_id = current_user.get("user_id")

    # TODO: Call resume service to delete resume

    return None


@router.get(
    "/",
    response_model=APIResponse[PaginatedResponse[ResumeResponse]],
    status_code=status.HTTP_200_OK,
    summary="List resumes",
    description="Get paginated list of user's resumes",
    responses={
        200: {"description": "Resumes retrieved successfully"},
        401: {"description": "Not authenticated"},
        500: {"description": "Internal server error"},
    },
)
async def list_resumes(
    current_user: CurrentUserDep,
    pagination: Annotated[PaginationParams, Depends()],
    resume_service: ResumeServiceDep = Depends(),
) -> APIResponse[PaginatedResponse[ResumeResponse]]:
    """
    List resumes.

    Returns paginated list of user's resumes.

    Query params:
    - page: Page number (default 1)
    - limit: Items per page (default 10, max 100)
    - sort_by: Sort field (default created_at)
    - sort_order: asc or desc (default desc)

    Returns:
    - Paginated list of resume objects
    """
    user_id = current_user.get("user_id")

    # TODO: Call resume service to list resumes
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
        message="Resumes retrieved successfully",
        data=paginated_response,
    )
