"""
API v1 Routers.

Exports all routers for registration with FastAPI app.
"""

from app.api.v1.routers.auth import router as auth_router
from app.api.v1.routers.health import router as health_router
from app.api.v1.routers.interviews import router as interviews_router
from app.api.v1.routers.reports import router as reports_router
from app.api.v1.routers.resumes import router as resumes_router
from app.api.v1.routers.users import router as users_router

__all__ = [
    "auth_router",
    "users_router",
    "resumes_router",
    "interviews_router",
    "reports_router",
    "health_router",
]
