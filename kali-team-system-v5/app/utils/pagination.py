"""
Pagination utilities for handling large result sets.
"""

from typing import TypeVar, Generic, List, Optional
from pydantic import BaseModel

T = TypeVar("T")

class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response."""
    items: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_prev: bool

    class Config:
        json_schema_extra = {
            "example": {
                "items": [],
                "total": 0,
                "page": 1,
                "page_size": 20,
                "total_pages": 0,
                "has_next": false,
                "has_prev": false
            }
        }

def paginate_query(query, page: int, page_size: int):
    """
    Paginate a SQLAlchemy query.

    Args:
        query: SQLAlchemy select query
        page: Page number (1-indexed)
        page_size: Number of items per page

    Returns:
        Tuple of (paginated_query, total_count)
    """
    # Get total count
    count_query = query.with_only_columns([func.count()]).order_by(None)
    total = query.session.execute(count_query).scalar()

    # Apply pagination
    paginated_query = query.limit(page_size).offset((page - 1) * page_size)

    return paginated_query, total

# Note: This is a simplified version. In practice, you'd need to import func from sqlalchemy
# and handle the query session properly.