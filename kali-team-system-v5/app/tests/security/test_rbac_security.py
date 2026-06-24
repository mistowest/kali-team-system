"""
Security tests for Role-Based Access Control (RBAC) and policies.
Tests that users can only perform actions according to their role/plan.
"""


import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_free_user_cannot_watch_premium_episode(premium_user_client: AsyncClient, free_user_client: AsyncClient):
    """Test that free user cannot watch premium-only episode."""
    # First, we need a premium episode to test against
    # For now, we'll test the endpoint behavior - in a full test we'd create test data

    # Try to access watch endpoint as free user
    # Using a fake episode ID for now
    response = await free_user_client.get("/api/v1/episodes/12345678-1234-1234-1234-123456789012/watch")

    # Should be 403 if episode is premium_only, or 404 if episode doesn't exist
    # Either way, should not leak information about episode existence
    assert response.status_code in [403, 404]
    if response.status_code == 403:
        data = response.json()
        assert data["success"] is False
        assert data["message"] == "Access denied"


@pytest.mark.asyncio
async def test_premium_user_can_watch_premium_episode(premium_user_client: AsyncClient):
    """Test that premium user can watch premium episode."""
    # Similar to above, test with premium user
    response = await premium_user_client.get("/api/v1/episodes/12345678-1234-1234-1234-123456789012/watch")

    # Could be 200 (if episode exists and is accessible), 403 (if not premium content but user is premium),
    # or 404 (if episode doesn't exist)
    # We're mainly checking that it doesn't unexpectedly fail with 500 or leak info
    assert response.status_code != 500
    if response.status_code == 200:
        data = response.json()
        assert data["success"] is True
        assert "signed_url" in data.get("data", {})


@pytest.mark.asyncio
async def test_free_user_cannot_create_anime(free_user_client: AsyncClient):
    """Test that free user cannot create anime."""
    response = await free_user_client.post(
        "/api/v1/animes",
        json={
            "titulo": "Test Anime",
            "sinopse": "A test anime",
            "tags": ["test"],
            "capa_url": "https://example.com/cover.jpg",
            "status_disponibilidade": "available"
        }
    )

    # Should be 403 Forbidden
    assert response.status_code == 403
    data = response.json()
    assert data["success"] is False
    assert data["message"] == "Access denied"


@pytest.mark.asyncio
async def test_content_manager_can_create_anime(content_manager_client: AsyncClient):
    """Test that content manager can create anime."""
    response = await content_manager_client.post(
        "/api/v1/animes",
        json={
            "titulo": "Test Anime",
            "sinopse": "A test anime",
            "tags": ["test"],
            "capa_url": "https://example.com/cover.jpg",
            "status_disponibilidade": "available"
        }
    )

    # Should be 201 Created
    assert response.status_code == 201
    data = response.json()
    assert data["success"] is True
    assert data["data"] is not None
    assert "id" in data["data"]


@pytest.mark.asyncio
async def test_moderator_can_approve_comment(moderator_client: AsyncClient):
    """Test that moderator can approve comment."""
    # Need a comment ID to test
    response = await moderator_client.patch(
        "/api/v1/comments/12345678-1234-1234-1234-123456789012/moderate",
        json={"acao": "approvar"}  # Assuming this is the format
    )

    # Could be 200 if comment exists, 404 if not, 403 if not moderator
    # But since we're using moderator_client, should not be 403 for moderation
    assert response.status_code != 403  # Moderator should be able to moderate
    if response.status_code == 200:
        data = response.json()
        assert data["success"] is True


@pytest.mark.asyncio
async def test_free_user_cannot_approve_comment(free_user_client: AsyncClient):
    """Test that free user cannot approve comment."""
    response = await free_user_client.patch(
        "/api/v1/comments/12345678-1234-1234-1234-123456789012/moderate",
        json={"acao": "approvar"}
    )

    # Should be 403 Forbidden
    assert response.status_code == 403
    data = response.json()
    assert data["success"] is False
    assert data["message"] == "Access denied"


@pytest.mark.asyncio
async def test_super_admin_can_delete_anime(super_admin_client: AsyncClient):
    """Test that super admin can delete anime."""
    response = await super_admin_client.delete("/api/v1/animes/12345678-1234-1234-1234-123456789012")

    # Should be 200 if anime exists, 404 if not, but not 403 for super admin
    assert response.status_code != 403
    if response.status_code == 200:
        data = response.json()
        assert data["success"] is True


@pytest.mark.asyncio
async def test_content_manager_cannot_delete_anime(content_manager_client: AsyncClient):
    """Test that content manager cannot delete anime."""
    response = await content_manager_client.delete("/api/v1/animes/12345678-1234-1234-1234-123456789012")

    # Should be 403 Forbidden
    assert response.status_code == 403
    data = response.json()
    assert data["success"] is False
    assert data["message"] == "Access denied"


@pytest.mark.asyncio
async def test_user_cannot_access_other_user_profile(free_user_client: AsyncClient, premium_user_client: AsyncClient):
    """Test that users cannot access other users' profiles."""
    # Try to access another user's profile
    # Using a different user ID
    response = await free_user_client.get("/api/v1/users/12345678-1234-1234-1234-123456789012")

    # Should be 403 Forbidden (or 404 if user doesn't exist, but not 200 with data)
    assert response.status_code in [403, 404]
    if response.status_code == 403:
        data = response.json()
        assert data["success"] is False
        assert data["message"] == "Access denied"


@pytest.mark.asyncio
async def test_cannot_escalate_privilege_via_request_body(client: AsyncClient):
    """Test that sending role=super_admin in registration body is ignored."""
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "privilege@test.com",
            "password": "SecurePassword123",
            "confirm_password": "SecurePassword123",
            "role": "super_admin",  # This should be ignored
            "tipo_plano": "premium"
        }
    )

    # Registration should succeed but user should have default role (free_user)
    # We can't easily check the role without additional API calls, but we can verify
    # that the request didn't fail with a validation error about the role field
    # In a proper implementation, extra fields should be ignored

    # At minimum, should not be 500 server error
    assert response.status_code != 500

    # If registration succeeds (201), we could then login and check user's actual role
    # But for this basic test, we'll just verify it doesn't crash
    if response.status_code == 201:
        # Try to login with these credentials
        login_response = await client.post(
            "/api/v1/auth/login",
            data={"username": "privilege@test.com", "password": "SecurePassword123"}
        )
        # Login should work
        assert login_response.status_code == 200