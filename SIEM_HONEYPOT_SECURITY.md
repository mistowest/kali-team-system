# SIEM, Discord webhook and honeypot hardening

Implemented controls:

- Low-interaction honeypot routes for fake admin, webhook, config and debug paths.
- Bait endpoints for client-side price manipulation and bait item claim attempts.
- Hidden registration field detection for forbidden fields such as `role_id`, `tipo_plano`, `client_price` and bait item identifiers.
- Deterministic interpretation of security signals with SIEM score and action taken.
- Application-level IP blocklist with temporary automatic blocks and super_admin unblock flow.
- Optional Discord webhook delivery using `DISCORD_WEBHOOK_URL_FILE`.
- SIEM-ready JSONL log at `SECURITY_SIEM_JSON_LOG_PATH`.
- Optional Wazuh single-node stack in `docker-compose.siem.yml`.

Safety decisions:

- Automatic permanent account deletion is not performed from logs alone. The system supports super_admin-driven permanent deletion/marking after review.
- Automatic IP block defaults to temporary. Permanent IP block is admin-controlled or explicitly enabled by `HONEYPOT_PERMANENT_BLOCK=true`.
- High-interaction honeypots are not embedded in the production app. They must be isolated in a separate environment.
