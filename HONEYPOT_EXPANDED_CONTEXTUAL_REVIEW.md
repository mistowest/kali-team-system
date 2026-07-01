# Expanded contextual honeypots and Wazuh readiness pass

## Scope

This pass expanded CalangoTube honeypots so they match the application domain instead of looking like generic traps. It also hardened frontend source handling and added lab bootstrap tooling for the application + Wazuh stack.

## Important limitation

Browser-delivered HTML/JS cannot be made unbreakably secret. The implemented control removes clean source from production containers, serves only `web/dist`, strips comments/sourcemaps and supports optional aggressive JavaScript obfuscation with `javascript-obfuscator`.

## Changes

- Centralized bait catalog in `app/security/honeypot_catalog.py`.
- Expanded bait anime IDs/slugs to include common fuzzing names and CalangoTube-specific hidden-content names.
- Exported bait wordlists in `wordlists/honeypot-bait/`.
- Expanded contextual web/API honeypots for admin, CMS, studio, moderation, billing, media keys, exports, source download, premium unlock, plan force and webhook probes.
- Updated Nginx so web honeypots are proxied to the API and not swallowed by static SPA fallback.
- Added stronger honeypot guard script and inline fallback guard in bait pages.
- Updated Wazuh rules and samples for contextual API/web honeypots.
- Added local/lab bootstrap script and Makefile target `make up-full`.
- Added documentation in `docs/` and `SYSTEM_SECURITY_DOCUMENTATION_INDEX.md`.

## Validation

```bash
python -m compileall -q app scripts
python -m py_compile app/db/migrations/env.py app/db/migrations/versions/*.py
python scripts/build_secure_frontend.py
python scripts/verify_supply_chain.py
```

Compose files parsed successfully:

```text
docker-compose.yml
docker-compose.siem.yml
```
