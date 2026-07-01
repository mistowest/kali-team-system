"""
Pagination utilities for handling list queries.
"""
from typing import TypeVar, Generic, List
from pydantic import BaseModel, Field, field_validator

T = TypeVar("T")
MAX_PAGE_SIZE = 100
MAX_PAGE = 10_000


class PageParams(BaseModel):
    """Pagination parameters with hard upper bounds."""
    page: int = Field(1, ge=1, le=MAX_PAGE)
    page_size: int = Field(20, ge=1, le=MAX_PAGE_SIZE)

    @property
    def skip(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


class PaginatedResponse(BaseModel, Generic[T]):
    """Paginated response wrapper."""
    items: List[T]
    total: int = Field(..., ge=0)
    page: int = Field(..., ge=1, le=MAX_PAGE)
    page_size: int = Field(..., ge=1, le=MAX_PAGE_SIZE)
    pages: int = Field(..., ge=0)
    has_next: bool
    has_prev: bool

    @classmethod
    def create(cls, items: List[T], total: int, page: int, page_size: int) -> "PaginatedResponse[T]":
        if page < 1 or page > MAX_PAGE or page_size < 1 or page_size > MAX_PAGE_SIZE:
            raise ValueError("Invalid pagination bounds")
        pages = (total + page_size - 1) // page_size
        return cls(items=items, total=total, page=page, page_size=page_size, pages=pages, has_next=page < pages, has_prev=page > 1)


def paginate_query(items: List[T], page_params: PageParams) -> List[T]:
    start = page_params.skip
    end = start + page_params.limit
    return items[start:end]
