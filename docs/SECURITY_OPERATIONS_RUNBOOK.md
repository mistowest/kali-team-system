# Security operations runbook

## Discord webhook

Enable only with a secret file:

```env
SECURITY_WEBHOOK_ENABLED=true
DISCORD_WEBHOOK_URL_FILE=/run/secrets/discord_webhook_url
SECURITY_WEBHOOK_MIN_SEVERITY=high
```

The webhook receives concise embeds with event type, interpretation, IP, score and action.

## Internal IP blocklist

List active blocks:

```http
GET /api/v1/security/ip-blocks
```

Manual block:

```http
POST /api/v1/security/ip-blocks
```

Unblock:

```http
POST /api/v1/security/ip-blocks/{block_id}/unblock
```

Permanent account deletion marker:

```http
POST /api/v1/security/users/{user_id}/permanently-delete
```

These administrative actions require `super_admin` plus recent auth/strong MFA policy.

## Honeypot response policy

- High-confidence honeypots can trigger temporary blocks automatically.
- Permanent blocks are administrative by default.
- Account deletion is never triggered automatically from a single honeypot event.
- NAT/proxy environments require careful review before permanent action.

## Incident flow

1. SIEM/Discord receives honeypot signal.
2. Check `event_type`, `client_addr`, `score`, `details.path`, `details.user_agent`.
3. If Wazuh Active Response blocked host traffic, confirm `DOCKER-USER` rule.
4. If internal app block triggered, review `/api/v1/security/ip-blocks`.
5. If secure source token succeeded and was not recognized, rotate `source_access_token_secret.txt` and rebuild/restart API.
6. For confirmed account abuse, mark account deleted only after admin review.
