"""
Security tests for injection attacks (SQLi, XSS, path traversal).
Tests that malicious inputs are properly handled and sanitized or rejected.
"""


import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_sql_injection_in_login_email_field(client: AsyncClient):
    """Test SQL injection attempts in login email field."""
    # Common SQL injection payloads
    sql_payloads = [
        "admin'--",
        "' OR '1'='1",
        "'; DROP TABLE usuarios;--",
        "' UNION SELECT * FROM usuarios--",
        "admin' /*"
    ]

    for payload in sql_payloads:
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": payload, "password": "anypassword"}
        )

        # Should not return 500 Internal Server Error (which would indicate SQL error)
        # Should return 401 Unauthorized with generic message or 400 Bad Request
        assert response.status_code != 500, f"SQL injection succeeded with payload: {payload}"

        # If it returns JSON, check for generic error message
        if response.headers.get("content-type", "").startswith("application/json"):
            data = response.json()
            # Should not contain SQL error details
            assert data.get("message") != "SQL syntax error"
            assert "sql" not in data.get("message", "").lower()
            assert "syntax" not in data.get("message", "").lower()
            assert "table" not in data.get("message", "").lower()


@pytest.mark.asyncio
async def test_sql_injection_in_search_params(client: AsyncClient):
    """Test SQL injection attempts in search parameters."""
    # Test in anime search endpoint
    sql_payloads = [
        "'; DROP TABLE animes;--",
        "' OR '1'='1",
        "'; DELETE FROM animes WHERE '1'='1",
        "' UNION SELECT senha_hash FROM usuarios--"
    ]

    for payload in sql_payloads:
        response = await client.get(f"/api/v1/animes?titulo={payload}")

        # Should not return 500
        assert response.status_code != 500, f"SQL injection in search succeeded with payload: {payload}"

        # Should return either 400 (bad request) or empty results
        # Never expose SQL errors
        if response.status_code == 200:
            data = response.json()
            # If we get results, they should be sanitized/empty, not contain injected data
            assert isinstance(data.get("data", []), list)
            # Check that no SQL leaked into response
            response_text = str(data)
            assert "SELECT" not in response_text.upper()
            assert "DROP" not in response_text.upper()
            assert "DELETE" not in response_text.upper()
            assert "UNION" not in response_text.upper()


@pytest.mark.asyncio
async def test_xss_in_comment_text(client: AsyncClient, free_user_client: AsyncClient):
    """Test XSS attempts in comment text."""
    # Common XSS payloads
    xss_payloads = [
        "<script>alert(1)</script>",
        "<img onerror=alert(1) src=x>",
        "<svg onload=alert(1)>",
        "javascript:alert(1)",
        "<body onload=alert(1)>",
        "';alert(1);//",
        "<iframe src=javascript:alert(1)></iframe>"
    ]

    # First need to be logged in and have an episode to comment on
    # For this test, we'll assume we can post to a episode (may fail if episode doesn't exist,
    # but we're checking that XSS payload doesn't cause script execution)

    for payload in xss_payloads:
        response = await free_user_client.post(
            "/api/v1/episodes/12345678-1234-1234-1234-123456789012/comments",
            json={"texto": payload}
        )

        # Should not return 500
        assert response.status_code != 500, f"XSS caused server error with payload: {payload}"

        # If comment was created (201), check that the stored text is sanitized
        if response.status_code == 201:
            data = response.json()
            comment_text = data.get("data", {}).get("texto", "")
            # The returned text should not contain the script tags
            assert "<script>" not in comment_text
            assert "</script>" not in comment_text
            assert "onerror" not in comment_text.lower()
            assert "onload" not in comment_text.lower()
            assert "javascript:" not in comment_text.lower()
            # Note: The actual sanitization might happen on storage/retrieval
            # This test checks that we don't store/execute the XSS payload


@pytest.mark.asyncio
async def test_path_traversal_in_episode_id(client: AsyncClient):
    """Test path traversal attempts in episode ID parameter."""
    # Path traversal payloads
    traversal_payloads = [
        "../../../etc/passwd",
        "..%2F..%2Fetc%2Fpasswd",
        "..\\..\\windows\\system32\\drivers\\etc\\hosts",
        "%2e%2e%2f%2e%2e%2fetc%2fpasswd",
        "....//....//etc/passwd",  # Double dot, single slash bypass
        "..%252f..%252fetc%252fpasswd"  # Double URL encoding
    ]

    for payload in traversal_payloads:
        # Test in episode watch endpoint
        response = await client.get(
            f"/api/v1/episodes/{payload}/watch"
        )

        # Should return 422 Unprocessable Entity (Pydantic UUID validation failure)
        # or 400 Bad Request, never 500 or expose internal paths
        assert response.status_code != 500, f"Path traversal caused server error with payload: {payload}"
        assert response.status_code in [400, 422, 404], f"Unexpected status for path traversal: {response.status_code}"

        # Check that response doesn't leak filesystem information
        if response.headers.get("content-type", "").startswith("application/json"):
            data = response.json()
            response_text = str(data)
            assert "etc/passwd" not in response_text
            assert "windows" not in response_text.lower()
            assert "system32" not in response_text.lower()
            assert "no such file" not in response_text.lower()
            assert "directory not found" not in response_text.lower()


@pytest.mark.asyncio
async def test_oversized_payload_rejected(client: AsyncClient):
    """Test that oversized payloads are rejected with 413."""
    # Create a large payload
    large_data = {
        "titulo": "A" * 10000,  # Very long title
        "sinopse": "B" * 50000,  # Very long synopsis
        "tags": ["tag"] * 1000,  # Many tags
    }

    response = await client.post("/api/v1/animes", json=large_data)

    # Should return 413 Payload Too Large or 422 Unprocessable Entity
    # Not 500 Internal Server Error
    assert response.status_code != 500, "Oversized payload caused server error"
    assert response.status_code in [413, 422, 400], f"Unexpected status for oversized payload: {response.status_code}"

    # Check that error message doesn't expose internal limits
    if response.status_code == 413 or response.status_code == 422:
        data = response.json()
        assert data["success"] is False
        # Message should be generic
        assert "internal" not in data.get("message", "").lower()
        assert "limit" not in data.get("message", "").lower() or "request" in data.get("message", "").lower()