# Security production hardening notes

This repository now enforces most high-risk controls in code. The remaining controls below depend on deployment pipeline or database topology and must be completed before production.

## Database authorization / RLS

The application enforces authorization in services and controllers. For stronger defense in depth, production deployments should use one of the following patterns:

1. PostgreSQL Row Level Security with request-scoped variables such as `SET LOCAL app.user_id` and `SET LOCAL app.role` inside every request transaction.
2. Restricted database roles and security-definer stored procedures for sensitive administrative operations.
3. Read/write separation with least-privilege users per worker class.

Do not enable RLS blindly while the API uses a single database role without setting request context, because legitimate application flows may break or policies may evaluate as anonymous.

## Supply chain pinning

The repository pins production Python package versions in `requirements.prod.lock`; production CI must install with hash checking only:

```bash
pip install --require-hashes -r requirements.prod.lock
```

Docker images should be deployed using immutable digests, for example `python:3.12.11-slim-bookworm@sha256:<digest>`, after the digest has been resolved and scanned by CI.

## Dynamic validation

This remediation did not execute DAST. Run the full integration suite, `alembic upgrade head`, dependency audit, image scan and DAST in an authorized staging environment before production.
