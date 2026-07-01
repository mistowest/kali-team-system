# Zero Mediums Remediation Pass

This pass closes the remaining production-impacting medium findings and related low/informational hardening items from the final static review.

Key policy decisions:

- Account lifecycle links use URL fragments (`#token=...`) instead of query strings to avoid reverse-proxy/request-line token exposure.
- `/api/v1/auth/password/reset/request` is treated as a public state-changing auth endpoint and requires same-origin validation.
- Password reset requests use a uniform response floor and exercise the SMTP setup path for ineligible accounts to reduce timing-based account enumeration.
- The migration job receives only the migration database secret. Alembic builds its DSN without loading full application signing secrets.
- Super-admin step-up has an email-based MFA challenge/verify flow. `REQUIRE_ADMIN_MFA=true` should only be enabled after at least one super-admin can receive account email.
- Deleted comments are soft-deleted first, then purged by the retention job after `DELETED_COMMENT_RETENTION_DAYS`.
- HLS support remains a strict subset. Segment lines and `#EXT-X-MAP:URI=...` are supported and rewritten through authenticated media endpoints. Other URI-bearing HLS tags remain blocked until explicitly implemented and tested.
