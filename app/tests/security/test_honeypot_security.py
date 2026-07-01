"""Regression tests proving decoy honeypots are not packaged or routed."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def test_honeypot_templates_are_not_packaged():
    assert not (ROOT / "web/templates/pages/honeypots").exists()


def test_decoy_web_routes_are_not_registered():
    routes_source = (ROOT / "app/routes/web.py").read_text()
    banned_paths = [
        "/hidden/special-episode",
        "/admin-panel/login",
        "/backup/.env.bak",
        "/debug/console",
        "/api/v1/internal",
    ]
    for path in banned_paths:
        assert path not in routes_source


def test_decoy_assets_are_not_present_in_nginx_image_context():
    dockerfile = (ROOT / "web/Dockerfile").read_text()
    assert "templates/pages/honeypots" not in dockerfile
    assert "COPY templates /usr/share/nginx/html" not in dockerfile
