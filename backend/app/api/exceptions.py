"""
Global exception handlers for API responses.

Maps domain exceptions to HTTP responses.
"""

from typing import Optional

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.shared.exceptions import (
    AppBaseException,
    AuthException,
    DomainException,
    ValidationException,
    InfrastructureException,
    EntityNotFoundException,
    InvalidSessionStateException,
    DuplicateEntityException,
)


class APIException(Exception):
    """Base API exception."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_code: Optional[str] = None,
        details: Optional[dict] = None,
    ):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code or "INTERNAL_SERVER_ERROR"
        self.details = details or {}
        super().__init__(self.message)


async def api_exception_handler(request: Request, exc: APIException) -> JSONResponse:
    """Handle API exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.message,
            "errors": [exc.error_code],
            "details": exc.details,
        },
    )


async def validation_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """Handle validation exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": "Validation error",
            "errors": [exc.detail],
        },
    )


async def auth_exception_handler(
    request: Request, exc: AuthException
) -> JSONResponse:
    """Handle authentication errors."""
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={
            "success": False,
            "message": str(exc),
            "errors": [exc.code],
        },
    )


async def domain_exception_handler(
    request: Request, exc: DomainException
) -> JSONResponse:
    """Handle domain exceptions."""
    return JSONResponse(
        status_code=exc.http_status,
        content={
            "success": False,
            "message": str(exc),
            "errors": [exc.code],
        },
    )


async def entity_not_found_handler(
    request: Request, exc: EntityNotFoundException
) -> JSONResponse:
    """Handle entity not found errors."""
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "success": False,
            "message": str(exc),
            "errors": [exc.code],
        },
    )


async def duplicate_entity_handler(
    request: Request, exc: DuplicateEntityException
) -> JSONResponse:
    """Handle duplicate entity errors."""
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={
            "success": False,
            "message": str(exc),
            "errors": [exc.code],
        },
    )


async def invalid_session_state_handler(
    request: Request, exc: InvalidSessionStateException
) -> JSONResponse:
    """Handle invalid session state errors."""
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "success": False,
            "message": str(exc),
            "errors": [exc.code],
        },
    )


async def validation_exception_handler(
    request: Request, exc: ValidationException
) -> JSONResponse:
    """Handle validation exceptions."""
    return JSONResponse(
        status_code=exc.http_status,
        content={
            "success": False,
            "message": str(exc),
            "errors": [exc.code],
            "detail": exc.detail,
        },
    )


async def infrastructure_exception_handler(
    request: Request, exc: InfrastructureException
) -> JSONResponse:
    """Handle infrastructure exceptions."""
    return JSONResponse(
        status_code=exc.http_status,
        content={
            "success": False,
            "message": str(exc),
            "errors": [exc.code],
        },
    )


async def app_base_exception_handler(
    request: Request, exc: AppBaseException
) -> JSONResponse:
    """Handle generic app exceptions."""
    return JSONResponse(
        status_code=exc.http_status,
        content={
            "success": False,
            "message": str(exc),
            "errors": [exc.code],
        },
    )


async def generic_error_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Handle generic errors."""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "message": "An unexpected error occurred",
            "errors": ["INTERNAL_SERVER_ERROR"],
        },
    )


def register_exception_handlers(app) -> None:
    """Register all exception handlers with FastAPI app."""
    app.add_exception_handler(APIException, api_exception_handler)
    app.add_exception_handler(AuthException, auth_exception_handler)
    app.add_exception_handler(DomainException, domain_exception_handler)
    app.add_exception_handler(EntityNotFoundException, entity_not_found_handler)
    app.add_exception_handler(DuplicateEntityException, duplicate_entity_handler)
    app.add_exception_handler(InvalidSessionStateException, invalid_session_state_handler)
    app.add_exception_handler(ValidationException, validation_exception_handler)
    app.add_exception_handler(InfrastructureException, infrastructure_exception_handler)
    app.add_exception_handler(AppBaseException, app_base_exception_handler)
    app.add_exception_handler(Exception, generic_error_handler)
