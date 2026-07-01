# Security Remediation Summary

This package remediates the 16 static review findings identified in the SAST and secure code review report. The changes were made without running DAST and without exercising the application through a live HTTP target.

## Remediated findings

1. Legacy authentication cookies are no longer accepted for authentication in production sensitive paths. Logout still clears and revokes legacy cookies as a cleanup path.
2. Administrative account lock is now separated from temporary brute force lockout. Login and password reset no longer reactivate administratively locked accounts.
3. Docker Compose now separates bootstrap PostgreSQL credentials from the runtime application database user. The runtime user is created without superuser, createdb or createrole privileges.
4. Premium entitlement expiry is now persisted and enforced through plan_expires_at and entitlement redemption expires_at.
5. Refresh token replay now increments session_version to invalidate active sessions for the affected subject.
6. Trusted proxy configuration is narrowed to the actual Nginx container IP and production validation rejects broad CIDRs.
7. Redis now requires authentication in Docker Compose and production settings reject unauthenticated default Redis endpoints.
8. Episode media references are constrained to the expected per episode namespace under episodes/<anime_id>/<episode_number>/.
9. JWT algorithm configuration is restricted to HMAC algorithms until asymmetric key handling is explicitly implemented.
10. Python dependencies now install from a hash checked lock. Docker image references are configurable by digest and a CI verifier was added.
11. HLS playlist size is checked before reading file contents into memory.
12. Role and plan changes are blocked for inactive, deleted, suspended or administratively locked accounts.
13. Media and watch endpoints now return a uniform 404 for unauthorized or nonexistent sensitive episode resources.
14. Rejected comment moderation now requires a non empty reason at schema and service level.
15. Settings now forbid unknown dotenv entries and include explicit fields for Compose operational variables.
16. LIKE wildcard characters are escaped in anime title searches to avoid wildcard abuse if the method is exposed.

## Validation performed

- `python -m compileall -q app` completed successfully.
- Production settings instantiation with hardened sample values completed successfully.
- Hash checked dependency lock was generated and validated with a Python 3.12 Linux dry run.
- `scripts/verify_supply_chain.py` was added and tested with digest style image references.

## Operational note

The project is prepared for digest pinned images through `PYTHON_BUILDER_IMAGE`, `PYTHON_RUNTIME_IMAGE`, `NGINX_IMAGE`, `POSTGRES_IMAGE` and `REDIS_IMAGE`. Production CI should set these variables with real `@sha256:` image digests and run `python scripts/verify_supply_chain.py` before building or deploying.
