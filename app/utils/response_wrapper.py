"""
Standardized response wrapper for API endpoints.
"""
from typing import Any, Optional, List
from pydantic import BaseModel, Field


class APIResponse(BaseModel):
    """Standard API response format."""

    success: bool = True
    message: str = "Operation executed successfully"
    data: Optional[Any] = None
    errors: List[str] = Field(default_factory=list)

    @classmethod
    def success_response(cls, data: Optional[Any] = None, message: str = "Operation executed successfully") -> "APIResponse":
        return cls(success=True, message=message, data=data, errors=[])

    @classmethod
    def error_response(cls, message: str = "An error occurred", errors: Optional[List[str]] = None) -> "APIResponse":
        return cls(success=False, message=message, data=None, errors=list(errors or []))


def wrap_response(data: Any = None, message: str = "Operation executed successfully") -> dict:
    """Create a standardized response dictionary without falsy-value mutation."""
    return {"success": True, "message": message, "data": data, "errors": []}
