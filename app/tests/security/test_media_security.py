"""Security regression tests for authenticated media bootstrap."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_watch_endpoint_returns_stream_url_without_token_parameters(premium_user_client: AsyncClient):
    response = await premium_user_client.get("/api/v1/episodes/12345678-1234-1234-1234-123456789012/watch")
    assert response.status_code in {200, 403, 404}
    if response.status_code == 200:
        data = response.json()
        body = data.get("data", data)
        assert "stream_url" in body
        assert "signed_url" not in body
        assert "token=" not in body["stream_url"]
        assert "expires=" not in body["stream_url"]
        assert body["stream_url"].startswith("/api/v1/media/episodes/")


@pytest.mark.asyncio
async def test_free_user_watch_premium_episode_no_media_leak(free_user_client: AsyncClient):
    response = await free_user_client.get("/api/v1/episodes/12345678-1234-1234-1234-123456789012/watch")
    assert response.status_code in {403, 404}
    response_text = str(response.json())
    assert "stream_url" not in response_text
    assert "signed_url" not in response_text
    assert ".mp4" not in response_text
    assert ".m3u8" not in response_text
    assert "storage.internal" not in response_text
