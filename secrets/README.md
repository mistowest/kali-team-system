# Production secret files

Create one file per Docker Compose secret before running the production Compose stack.
Do not commit real values. Each file should contain only the raw secret value and a trailing newline is acceptable.

Required files:

- postgres_bootstrap_password.txt
- postgres_app_password.txt
- postgres_migration_password.txt
- redis_password.txt
- app_secret_key.txt
- access_token_secret.txt
- refresh_token_secret.txt
- csrf_signing_secret.txt
- audit_hash_secret.txt
- entitlement_signing_secret.txt
- email_token_secret.txt
- password_reset_secret.txt
- smtp_password.txt
- discord_webhook_url.txt (optional; required only when SECURITY_WEBHOOK_ENABLED=true)

Redis: create secrets/redis.conf from secrets/redis.conf.example and keep requirepass synchronized with redis_password.txt. In production, manage both through your secret manager.

Discord webhook alerts are optional. Keep the webhook URL in discord_webhook_url.txt and never commit a real webhook.

- `source_access_token_secret.txt`: random 48+ byte secret used to sign short-lived `/__source/...?...` operator source-access URLs. Generate with `openssl rand -base64 48`.
