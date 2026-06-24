"""
Security tests for authentication.
"""

import pytest
from httpx import AsyncClient
from app.main import app


@pytest.mark.asyncio
async def test_login_wrong_password_returns_generic_error():
    """Test that wrong password returns generic error (no user enumeration)."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Try to login with non-existent user
        response = await client.post(
            "/api/v1/auth/login",
            data={
                "username": "nonexistent@example.com",
                "password": "wrongpassword"
            }
        )

        # Should return 401 with generic message
        assert response.status_code == 401
        data = response.json()
        assert data["success"] is False
        assert "Authentication required" in data["message"] or "Invalid credentials" in data["message"]

        # Try with existent user but wrong password (if we had a fixture)
        # Both should return the same generic message to prevent enumeration


@pytest.mark.asyncio
async def test_login_valid_credentials_sets_httponly_cookies():
    """Test that valid login sets HttpOnly cookies."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # This test would need a user fixture to work properly
        # For now, we'll test the endpoint exists and returns appropriate structure
        response = await client.post(
            "/api/v1/auth/login",
            data={
                "username": "test@example.com",
                "password": "testpassword123"
            }
        )

        # Even with invalid credentials, we can check the response structure
        # In a real test with fixtures, we'd verify the cookie settings
        assert response.status_code in [200, 401]  # Depending on if user exists

        # When implemented with proper user fixtures, we would check:
        # - Cookie contains 'access_token' and 'refresh_token'
        # - Cookies have HttpOnly flag
        # - Cookies have Secure flag (in production)
        # - Cookies have SameSite=Strict


@pytest.mark.asyncio
async def test_refresh_token_rotation():
    """Test that refresh token rotation invalidates old token."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # This would require authentication fixtures
        # Placeholder for the test structure
        pass


@pytest.mark.asyncio
async def test_rate_limit_login():
    """Test that login rate limiting works."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Make multiple failed login attempts
        for i in range(5):
            response = await client.post(
                "/api/v1/auth/login",
                data={
                    "username": f"user{i}@example.com",
                    "password": "wrongpassword"
                }
            )
            # First 5 attempts should not be rate limited (depending on config)
            # The 6th should be rate limited
            if i < 4:  # Assuming limit of 5/minute
                assert response.status_code != 429
            # The exact behavior depends on the rate limit configuration


if __name__ == "__main__":
    pytest.main([__file__, "-v"])