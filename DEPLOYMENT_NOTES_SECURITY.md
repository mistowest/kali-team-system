# Security deployment notes

- Run Alembic only through the one-off `migrate` service. Production API containers reject `RUN_MIGRATIONS=true`.
- After the migration that introduces `last_authenticated_at`, existing admin sessions must reauthenticate before critical admin actions. This is intentional step-up behavior.
- Production must set `SERVE_FRONTEND_FROM_API=false`; frontend pages/assets are served by the web tier.
- Supported HLS subset: normal media segment lines plus same-origin `#EXT-X-MAP:URI=...` init segments rewritten through authenticated media endpoints. Encryption keys and variant playlist URI tags remain unsupported until explicit key-management/variant authorization is implemented.
- Set `REQUIRE_ADMIN_MFA=true` only after provisioning `mfa_enabled` and `mfa_verified_at` via a strong factor workflow; when enabled, critical `super_admin` actions require recent MFA in addition to recent primary authentication.
