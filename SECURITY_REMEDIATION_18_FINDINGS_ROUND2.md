# Security remediation, post-review round 2

This package addresses the 18 findings from the static review of `kali-team-system-v5-remediated-18-findings(1).zip` without executing DAST or running the application as an HTTP target.

## Fixed findings

1. Refresh duplicate race no longer clears cookies. A dedicated `RefreshDuplicateWithinGrace` exception returns `409` without expiring valid freshly rotated cookies.
2. Password reset delivery failure now clears `password_reset_token_hash` and `password_reset_expires_at` before returning the generic response.
3. Approved comments on premium episodes now require watch access. Unauthorized users receive a uniform not-found response.
4. The `locked` migration is conservative and no longer auto-reactivates accounts that may have been administratively locked.
5. `requirements.txt` now delegates to the hash-checked production lock. Human-editable ranges were moved to `requirements.in`.
6. Docker Compose now uses secret files for Postgres, Redis and application signing secrets. The application supports `_FILE` settings and constructs authenticated Redis URLs from secret files.
7. Email outbox records now carry retention metadata and the purge job deletes or minimizes expired outbox data.
8. Expired verification and password-reset token hashes are cleared immediately when encountered and by the purge job.
9. HLS playlist parsing is cached by path, mtime, size and episode ID to avoid repeated parse amplification per segment.
10. Media rate limits were split into stream, playlist and HLS segment buckets with separate production settings.
11. The API service is no longer published on the host loopback port in Compose; it is exposed only inside the Docker network.
12. User responses now expose `effective_plan` and `plan_status` so expired premium plans are not misreported as active.
13. Critical user administration actions now require recent primary authentication via `last_authenticated_at` and `require_recent_auth`.
14. Public list endpoints were capped at smaller page sizes; authenticated/admin list endpoints use separate caps.
15. Comment deletion now writes an audit snapshot before removal.
16. Frontend CSRF fallback to legacy `csrf_token` was removed. The frontend reads only `__Host-csrf_token`.
17. The supply-chain verification script now enforces digest-pinned image refs, the hash-checked requirements wrapper and critical dependency pins.
18. The purge loop now handles revoked tokens, expired auth tokens and outbox retention in one formal operational job.

## Static validation performed

- `python -m compileall -q app scripts`
- production `Settings()` instantiation with synthetic secret files and digest-pinned image references
- `docker-compose.yml` YAML parsing
- `scripts/verify_supply_chain.py` with synthetic digest-pinned image references
- regression greps for legacy CSRF fallback, `le=1000`, direct API host port mapping and unsafe locked-account reactivation migration

No DAST, HTTP crawling, fuzzing or runtime target testing was performed.
