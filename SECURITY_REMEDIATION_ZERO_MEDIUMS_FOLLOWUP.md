# Zero-medium follow-up remediation

This build addresses the final medium-severity production blockers from the latest static review.

## Implemented changes

1. Production frontend delivery is fully edge-served by Nginx. Static HTML pages are rendered into `web/public/`, the web image copies only `public/` and `static/`, and `location /` no longer proxies to the API.
2. The first `super_admin` bootstrap now marks the account email as verified and records password/auth timestamps so production deployments with `EMAIL_VERIFICATION_REQUIRED=true` can log in immediately after bootstrap.
3. Administrative email step-up now tracks failed attempts per challenge and invalidates the challenge after `ADMIN_MFA_MAX_ATTEMPTS`.
4. Email step-up verification no longer sets `mfa_enabled`; it records `admin_step_up_verified_at`, keeping strong MFA enrollment separate from temporary step-up.
5. Password reset no longer probes or sends SMTP synchronously inside the request. Eligible accounts enqueue a post-commit delivery task, while ineligible accounts do no SMTP work and return under the same timing floor.
6. Verification, reset and admin step-up emails are now scheduled as post-commit tasks. SMTP is never attempted before the token hash transaction commits.
7. `/api/v1/auth/me` now returns the full effective user state through `UserResponse`.
8. Premium plan comparisons in `EpisodeService` normalize naive datetimes before comparing against UTC.
9. The generic `requirements.lock` was renamed to `requirements.test.lock` to avoid accidental production installation of test/dev dependencies.
10. Nginx rate limits are split across auth, media and general API routes.

## Validation performed

- `python -m compileall -q app scripts`
- `python -m py_compile app/db/migrations/env.py app/db/migrations/versions/*.py`
- Parsed `docker-compose.yml` with PyYAML.
- Instantiated production-like settings with synthetic secret files.
- Executed `scripts/verify_supply_chain.py` with synthetic digest-pinned image references.

No DAST or dynamic HTTP testing was performed.
