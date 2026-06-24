"""
Pagination utilities for handling list queries.
"""
from typing import TypeVar, Generic, List, Optional
from pydantic import BaseModel

T = TypeVar("T")


class PageParams(BaseModel):
    """Pagination parameters."""
    page: int = 1
    page_size: int = 20

    @property
    def skip(self) -> int:
        """Number of items to skip for pagination."""
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        """Maximum number of items to return."""
        return self.page_size


class PaginatedResponse(BaseModel, Generic[T]):
    """Paginated response wrapper."""
    items: List[T]
    total: int
    page: int
    page_size: int
    pages: int
    has_next: bool
    has_prev: bool

    @classmethod
    def create(
        cls,
        items: List[T],
        total: int,
        page: int,
        page_size: int
    ) -> "PaginatedResponse[T]":
        """
        Create a paginated response.

        Args:
            items: List of items for current page
            total: Total number of items
            page: Current page number
            page_size: Number of items per page

        Returns:
            PaginatedResponse[T]: Paginated response
        """
        pages = (total + page_size - 1) // page_size  # Ceiling division
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            pages=pages,
            has_next=page < pages,
            has_prev=page > 1
        )


def paginate_query(
    items: List[T],
    page_params: PageParams
) -> List[T]:
    """
    Paginate a list of items.

    Args:
        items: List of items to paginate
        page_params: Pagination parameters

    Returns:
        List[T]: Paginated subset of items
    """
    start = page_params.skip
    end = start + page_params.limit
    return items[start:end]