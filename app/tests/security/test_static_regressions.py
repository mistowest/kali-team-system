"""Static security regression tests for hardened contracts."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def test_auth_responses_do_not_expose_jwt_fields():
    auth_schemas = (ROOT / "app/models/schemas/auth_schemas.py").read_text()
    assert "access_token: str" not in auth_schemas
    assert "refresh_token: str" not in auth_schemas
    assert "RefreshTokenRequest" not in auth_schemas


def test_frontend_does_not_expose_global_api_client_or_signed_urls():
    js = "\n".join(path.read_text() for path in (ROOT / "web/static/js").rglob("*.js"))
    assert "window.apiFetch" not in js
    assert "signed_url" not in js


def test_public_comments_do_not_accept_approved_only_query():
    controller = (ROOT / "app/controllers/comment_controller.py").read_text()
    public_block = controller.split('async def get_comments_by_episode(', 1)[1].split('async def get_comments_by_episode_for_moderation', 1)[0]
    assert "approved_only: bool" not in public_block
    assert "approved_only=True" in public_block
