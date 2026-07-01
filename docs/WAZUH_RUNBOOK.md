# Wazuh runbook

## Local/lab bootstrap

Generate local secrets and a lab `.env.local`:

```bash
make bootstrap-local
```

Build frontend and start application + Wazuh stack:

```bash
make up-full
```

This uses non-digest image tags for lab convenience. Production must use digest-pinned images from `.env.example.production`.

## Production posture

Production should use:

```text
requirements.prod.lock + --require-hashes
digest-pinned images
Docker secrets or external secret manager
Wazuh Manager/Indexer/Dashboard with production certificates
Wazuh Agent on the Docker host for DOCKER-USER Active Response
```

## Wazuh assets

```text
siem/wazuh/decoders/local_decoder.xml
siem/wazuh/rules/local_rules.xml
siem/wazuh/manager/ossec.conf.snippet.xml
siem/wazuh/active-response/bin/smart-docker-block.py
siem/wazuh/tests/*.json
```

## Log ingestion

The application writes SIEM JSONL logs to:

```text
data/logs/security-events.jsonl
```

`docker-compose.siem.yml` mounts this directory into Wazuh Manager at:

```text
/var/ossec/calangotube-logs/security-events.jsonl
```

The `ossec.conf.snippet.xml` includes a matching `<localfile>` block.

## Active Response

For Docker network blocking, install the script on the Docker host Wazuh agent:

```bash
sudo install -o root -g wazuh -m 0750 siem/wazuh/active-response/bin/smart-docker-block.py /var/ossec/active-response/bin/smart-docker-block.py
sudo systemctl restart wazuh-agent
```

The script blocks in the `DOCKER-USER` chain, because Docker NAT can bypass simple `INPUT` rules.

Dry-run test:

```bash
SMART_BLOCK_DRY_RUN=true /var/ossec/active-response/bin/smart-docker-block.py < siem/wazuh/tests/sample-active-response.json
```

## Wazuh logtest

Inside Wazuh Manager:

```bash
/var/ossec/bin/wazuh-logtest
```

Paste samples from:

```text
siem/wazuh/tests/contextual-api-honeypot.json
siem/wazuh/tests/contextual-web-honeypot.json
siem/wazuh/tests/fake_admin_success.json
siem/wazuh/tests/bait_anime_access.json
siem/wazuh/tests/client_tamper.json
siem/wazuh/tests/secure-key-failed.json
```

## Geo/ASN policy

`smart-docker-block.py` enriches IPs and distinguishes:

- non-BR IPs
- BR hosting/datacenter/proxy/VPN-like networks
- known BR residential/mobile ISP strings
- unknown BR providers

This is a containment heuristic. It is not proof of identity. Tune allow/block keywords with production telemetry.
