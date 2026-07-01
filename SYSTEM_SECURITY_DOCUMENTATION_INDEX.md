# CalangoTube security documentation index

## Production hardening

- `SECURITY_PRODUCTION_HARDENING.md`
- `DEPLOYMENT_NOTES_SECURITY.md`
- `.env.example.production`
- `secrets/README.md`

## SIEM, Wazuh and response

- `SIEM_HONEYPOT_SECURITY.md`
- `SIEM_WAZUH_HONEYPOT_ACTIVE_RESPONSE.md`
- `docs/WAZUH_RUNBOOK.md`
- `docs/SECURITY_OPERATIONS_RUNBOOK.md`
- `siem/wazuh/README.md`

## Honeypots and bait items

- `docs/HONEYPOT_ARCHITECTURE.md`
- `HONEYPOT_BAIT_ADMIN_REVIEW.md`
- `app/security/honeypot_catalog.py`
- `wordlists/honeypot-bait/contextual-web-paths.txt`
- `wordlists/honeypot-bait/contextual-api-paths.txt`
- `wordlists/honeypot-bait/bait-anime-slugs.txt`

## Obfuscation and source access

- `docs/OBFUSCATION_AND_SOURCE_ACCESS.md`
- `scripts/build_secure_frontend.py`
- `scripts/generate_secure_source_url.py`
- `scripts/rotate_source_access_secret.sh`

## Local/lab bootstrap

- `Makefile`
- `scripts/bootstrap_local_stack.py`

Commands:

```bash
make bootstrap-local
make build-frontend
make up-full
make down-full
```

## Remediation records

- `SECURITY_REMEDIATION_SUMMARY.md`
- `SECURITY_REMEDIATION_18_FINDINGS.md`
- `SECURITY_REMEDIATION_18_FINDINGS_ROUND2.md`
- `SECURITY_REMEDIATION_ZERO_MEDIUMS.md`
- `SECURITY_REMEDIATION_ZERO_MEDIUMS_FOLLOWUP.md`
- `SECURITY_REMEDIATION_ZERO_MEDIUMS_FINAL_PASS.md`
- `SECURITY_REMEDIATION_ZERO_MEDIUMS_NO_MEDIUM_PLUS_FINAL.md`
