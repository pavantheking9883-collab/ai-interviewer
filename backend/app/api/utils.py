"""
API utility functions.

Pagination, response helpers, and common utilities.
"""

from typing import TypeVar, Generic

from app.api.v1.schemas import PaginatedResponse, PaginationParams

T = TypeVar("T")


class PaginationHelper(Generic[T]):
    """Helper for pagination calculations."""

    @staticmethod
    def calculate_pages(total: int, limit: int) -> int:
        """Calculate total number of pages."""
        if limit == 0:
            return 0
        return (total + limit - 1) // limit

    @staticmethod
    def calculate_skip(page: int, limit: int) -> int:
        """Calculate skip offset for database queries."""
        return (page - 1) * limit

    @staticmethod
    def build_paginated_response(
        items: list[T],
        total: int,
        page: int,
        limit: int,
    ) -> PaginatedResponse[T]:
        """Build paginated response."""
        pages = PaginationHelper.calculate_pages(total, limit)
        return PaginatedResponse(
            items=items,
            total=total,
            page=page,
            limit=limit,
            pages=pages,
        )

    @staticmethod
    def validate_pagination(params: PaginationParams) -> None:
        """Validate pagination parameters."""
        if params.page < 1:
            raise ValueError("page must be >= 1")
        if params.limit < 1:
            raise ValueError("limit must be >= 1")
        if params.limit > 100:
            raise ValueError("limit must be <= 100")
