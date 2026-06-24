"""
Response wrapper for standardizing API responses.
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel

class ApiResponse(BaseModel):
    """Standard API response envelope."""
    success: bool
    message: str
    data: Optional[Any] = None
    errors: Optional[List[str]] = None

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "Operation executed successfully",
                "data": {},
                "errors": []
            }
        }

def create_response(
    success: bool = True,
    message: str = "Operation executed successfully",
    data: Any = None,
    errors: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Create a standardized API response.

    Args:
        success: Whether the operation was successful
        message: Human-readable message
        data: Response data (can be any type)
        errors: List of error messages (if any)

    Returns:
        Dictionary matching the ApiResponse schema
    """
    response = {
        "success": success,
        "message": message,
        "data": data,
        "errors": errors or []
    }
    # Remove None values to keep response clean
    return {k: v for k, v in response.items() if v is not None}

def paginate_data(items: list, page: int, page_size: int) -> Dict[str, Any]:
    """
    Paginate a list of items.

    Args:
        items: List of items to paginate
        page: Page number (1-indexed)
        page_size: Number of items per page

    Returns:
        Dictionary with paginated results and metadata
    """
    total = len(items)
    start = (page - 1) * page_size
    end = start + page_size
    paginated_items = items[start:end]

    return {
        "items": paginated_items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
        "has_next": page < ((total + page_size - 1) // page_size),
        "has_prev": page > 1
    }