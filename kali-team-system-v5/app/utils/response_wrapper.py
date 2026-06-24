"""
Standardized response wrapper for API endpoints.
"""
from typing import Any, Optional, List
from pydantic import BaseModel


class APIResponse(BaseModel):
    """
    Standard API response format.

    All API endpoints should return data in this format.
    """
    success: bool = True
    message: str = "Operation executed successfully"
    data: Optional[Any] = None
    errors: List[str] = []

    @classmethod
    def success_response(
        cls,
        data: Optional[Any] = None,
        message: str = "Operation executed successfully"
    ) -> "APIResponse":
        """
        Create a success response.

        Args:
            data: Response data
            message: Success message

        Returns:
            APIResponse: Success response object
        """
        return cls(
            success=True,
            message=message,
            data=data,
            errors=[]
        )

    @classmethod
    def error_response(
        cls,
        message: str = "An error occurred",
        errors: Optional[List[str]] = None
    ) -> "APIResponse":
        """
        Create an error response.

        Args:
            message: Error message
            errors: List of specific error details

        Returns:
            APIResponse: Error response object
        """
        return cls(
            success=False,
            message=message,
            data=None,
            errors=errors or []
        )


def wrap_response(data: Any = None, message: str = "Operation executed successfully") -> dict:
    """
    Wrapper function to create standardized response dictionary.

    Args:
        data: Response data
        message: Response message

    Returns:
        dict: Standardized response dictionary
    """
    return {
        "success": True,
        "message": message,
        "data": data or {},
        "errors": []
    }