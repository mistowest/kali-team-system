#!/usr/bin/env python3
"""Generate local/lab secrets and .env for the full app + Wazuh stack.

This is intentionally a lab convenience. Production should use a real secret
manager and digest-pinned image references from .env.example.production.
"""
from __future__ import annotations

import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECRETS = ROOT / "secrets"
DATA_LOGS = ROOT / "data" / "logs"

def token(n: int = 48) -> str:
    return secrets.token_urlsafe(n)

secret_files = {
    "postgres_bootstrap_password.txt": token(32),
    "postgres_app_password.txt": token(32),
    "postgres_migration_password.txt": token(32),
    "redis_password.txt": token(32),
    "app_secret_key.txt": token(48),
    "access_token_secret.txt": token(48),
    "refresh_token_secret.txt": token(48),
    "csrf_signing_secret.txt": token(48),
    "audit_hash_secret.txt": token(48),
    "entitlement_signing_secret.txt": token(48),
    "email_token_secret.txt": token(48),
    "password_reset_secret.txt": token(48),
    "smtp_password.txt": token(24),
    "discord_webhook_url.txt": "",
    "source_access_token_secret.txt": token(48),
}

SECRETS.mkdir(exist_ok=True)
for name, value in secret_files.items():
    path = SECRETS / name
    if not path.exists():
        path.write_text(value + "\n", encoding="utf-8")
        path.chmod(0o600)

redis_pass = (SECRETS / "redis_password.txt").read_text(encoding="utf-8").strip()
redis_conf = SECRETS / "redis.conf"
if not redis_conf.exists():
    redis_conf.write_text(f"appendonly yes\nrequirepass {redis_pass}\nprotected-mode yes\n", encoding="utf-8")
    redis_conf.chmod(0o600)

DATA_LOGS.mkdir(parents=True, exist_ok=True)
(DATA_LOGS / ".gitkeep").touch()

local_env = ROOT / ".env.local"
if not local_env.exists():
    local_env.write_text("""# Local/lab generated config. Do not use as production hardening baseline.
ENVIRONMENT=development
DEBUG=false
ENABLE_API_DOCS=false
PUBLIC_BASE_URL=http://localhost:4321
ALLOWED_HOSTS=["localhost","127.0.0.1","api","web"]
ALLOWED_ORIGINS=["http://localhost:4321"]
EMAIL_VERIFICATION_REQUIRED=false
REQUIRE_EMAIL_DELIVERY=false
SMTP_HOST=localhost
SMTP_PORT=1025
SMTP_TLS=false
SMTP_USER=
EMAILS_FROM_EMAIL=no-reply@calangotube.local
EMAILS_FROM_NAME=CalangoTube Lab
REQUIRE_ADMIN_STEP_UP=true
REQUIRE_STRONG_ADMIN_MFA=false
SECURITY_WEBHOOK_ENABLED=false
SOURCE_ACCESS_ENABLED=false
PYTHON_BUILDER_IMAGE=python:3.12.11-slim-bookworm
PYTHON_RUNTIME_IMAGE=python:3.12.11-slim-bookworm
NGINX_IMAGE=nginx:1.29.3-alpine
POSTGRES_IMAGE=postgres:16.11-alpine
REDIS_IMAGE=redis:7.4.7-alpine
WAZUH_VERSION=4.14.5
WAZUH_MANAGER_API_USER=wazuh-wui
WAZUH_MANAGER_API_PASSWORD={wazuh_api}
WAZUH_DASHBOARD_USERNAME=admin
WAZUH_DASHBOARD_PASSWORD={wazuh_dash}
""".format(wazuh_api=token(24), wazuh_dash=token(24)), encoding="utf-8")
    local_env.chmod(0o600)

print("Generated local secrets and .env.local")
print("Run: docker compose --env-file .env.local -f docker-compose.yml -f docker-compose.siem.yml up -d --build")
