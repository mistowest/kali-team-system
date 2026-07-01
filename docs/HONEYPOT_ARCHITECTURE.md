# CalangoTube contextual honeypot architecture

## Design goal

The project uses low-interaction honeypots and honeytokens that match a streaming platform. The goal is to detect reconnaissance, fuzzing, bot form submission, price/plan tampering, fake admin probing and hidden-catalog abuse without exposing real production systems.

High-interaction honeypots are intentionally not deployed inside the production application. They require isolated infrastructure to avoid pivot risk.

## Honeypot categories

### Fake administrative surfaces

Examples:

```text
/admin
/admin/login
/administrator
/adm
/painel-admin
/painel-administrativo
/cms
/studio
/content-admin
/moderation
```

`admin:admin` on the fake panel triggers a critical SIEM signal and displays the bait page.

### Contextual API baits

Examples:

```text
/api/v1/admin/source/download
/api/v1/admin/users/export
/api/v1/admin/system/backup
/api/v1/content/upload
/api/v1/media/signing-key
/api/v1/media/signed-url/debug
/api/v1/subscriptions/free-premium
/api/v1/premium/unlock
/api/v1/users/me/plan/force
```

These paths are not part of the legitimate API. Touching them is treated as reconnaissance or tampering.

### Bait anime, Club Penguin style

Bait anime identifiers are unavailable through legitimate UI/API flows. Access indicates URL tampering, fuzzing or use of hidden catalog cheats.

The catalog is defined in:

```text
app/security/honeypot_catalog.py
```

Supporting lists are exported to:

```text
wordlists/honeypot-bait/bait-anime-slugs.txt
wordlists/honeypot-bait/contextual-api-paths.txt
wordlists/honeypot-bait/contextual-web-paths.txt
```

### Hidden form fields and overposting

Forms include hidden honey fields such as `website_url`. Backend also treats fields like `client_price`, `premium_price`, `role_id`, `tipo_plano`, `bait_item`, `super_admin` and similar as tamper signals when supplied by browser flows.

### Client tamper signals

Honeypot pages include a guard that reports best-effort anti-inspection signals to:

```text
/api/v1/security/bait/client-tamper
```

## SIEM event model

All signals are normalized by `SecurityMonitoringService` and emitted as JSONL to:

```text
/app/data/logs/security-events.jsonl
```

Fields include:

```text
app, type, event_type, timestamp, severity, score, client_addr, src_ip, interpretation, action_taken, details
```

## Blocking model

The application supports temporary internal blocking by IP via `security_ip_blocks`. Permanent blocking and permanent account deletion are administrative actions requiring super_admin + recent auth/strong MFA policy.

NAT and residential IPs can create collateral damage. Automatic permanent blocking is intentionally disabled by default.
