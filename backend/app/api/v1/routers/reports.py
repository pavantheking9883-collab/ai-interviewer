"""
Reports Router.

Endpoints:
- GET /api/v1/reports/{report_id} - Get report
- GET /api/v1/reports - List reports (paginated)
- GET /api/v1/interviews/{interview_id}/report - Get report for interview
"""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.dependencies import (
    CurrentUserDep,
    ReportServiceDep,
)
from app.api.v1.schemas import (
    APIResponse,
    PaginatedResponse,
    PaginationParams,
    ReportListResponse,
    ReportResponse,
)

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get(
    "/{report_id}",
    response_model=APIResponse[ReportResponse],
    status_code=status.HTTP_200_OK,
    summary="Get report",
    description="Get interview report with scores and feedback",
    responses={
        200: {"description": "Report retrieved successfully"},
        401: {"description": "Not authenticated"},
        404: {"description": "Report not found"},
        500: {"description": "Internal server error"},
    },
)
async def get_report(
    report_id: str,
    current_user: CurrentUserDep,
    report_service: ReportServiceDep = Depends(),
) -> APIResponse[ReportResponse]:
    """
    Get report.

    Returns detailed interview report with scores, feedback, and analysis.

    Path params:
    - report_id: Report ID

    Returns:
    - Report object with scores and feedback
    """
    user_id = current_user.get("user_id")

    # TODO: Call report service to get report
    # For now, return mock response
    report_response = ReportResponse(
        id=report_id,
        interview_id="mock-interview-id",
        user_id=user_id,
        title="Interview Report - Python Backend Developer",
        overall_score=78.5,
        technical_score=82.0,
        communication_score=75.0,
        summary="Good technical knowledge...",
        created_at="2026-07-06T12:00:00Z",
    )

    return APIResponse(
        success=True,
        message="Report retrieved successfully",
        data=report_response,
    )


@router.get(
    "/",
    response_model=APIResponse[PaginatedResponse[ReportListResponse]],
    status_code=status.HTTP_200_OK,
    summary="List reports",
    description="Get paginated list of user's interview reports",
    responses={
        200: {"description": "Reports retrieved successfully"},
        401: {"description": "Not authenticated"},
        500: {"description": "Internal server error"},
    },
)
async def list_reports(
    current_user: CurrentUserDep,
    pagination: Annotated[PaginationParams, Depends()],
    report_service: ReportServiceDep = Depends(),
) -> APIResponse[PaginatedResponse[ReportListResponse]]:
    """
    List reports.

    Returns paginated list of user's interview reports.

    Query params:
    - page: Page number (default 1)
    - limit: Items per page (default 10, max 100)
    - sort_by: Sort field (default created_at)
    - sort_order: asc or desc (default desc)

    Returns:
    - Paginated list of report objects (summary only)
    """
    user_id = current_user.get("user_id")

    # TODO: Call report service to list reports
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
        message="Reports retrieved successfully",
        data=paginated_response,
    )


@router.get(
    "/interviews/{interview_id}/report",
    response_model=APIResponse[ReportResponse],
    status_code=status.HTTP_200_OK,
    summary="Get interview report",
    description="Get report for a specific interview",
    responses={
        200: {"description": "Report retrieved successfully"},
        401: {"description": "Not authenticated"},
        404: {"description": "Interview or report not found"},
        500: {"description": "Internal server error"},
    },
)
async def get_interview_report(
    interview_id: str,
    current_user: CurrentUserDep,
    report_service: ReportServiceDep = Depends(),
) -> APIResponse[ReportResponse]:
    """
    Get interview report.

    Returns the report associated with a specific interview.

    Path params:
    - interview_id: Interview ID

    Returns:
    - Report object with scores and feedback
    """
    user_id = current_user.get("user_id")

    # TODO: Call report service to get report for interview
    # For now, return mock response
    report_response = ReportResponse(
        id="mock-report-id",
        interview_id=interview_id,
        user_id=user_id,
        title="Interview Report - Python Backend Developer",
        overall_score=78.5,
        technical_score=82.0,
        communication_score=75.0,
        summary="Good technical knowledge...",
        created_at="2026-07-06T12:00:00Z",
    )

    return APIResponse(
        success=True,
        message="Report retrieved successfully",
        data=report_response,
    )
