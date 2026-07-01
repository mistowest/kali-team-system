# CalangoTube Wazuh integration

This directory contains Wazuh assets for CalangoTube honeypots, secure source access, Discord/SIEM events and Docker-host blocking.

## Quick local/lab start

From the repository root:

```bash
make up-full
```

This runs:

1. `scripts/bootstrap_local_stack.py` to generate local secret files and `.env.local`.
2. `scripts/build_secure_frontend.py` to build `web/dist`.
3. `docker compose --env-file .env.local -f docker-compose.yml -f docker-compose.siem.yml up -d --build`.

Local mode is for lab validation. Production must use digest-pinned images, real TLS/certs and a real secret manager.

## Files

- `decoders/local_decoder.xml`: JSON decoder for CalangoTube security events.
- `rules/local_rules.xml`: rules for honeypots, bait events, source access and client tamper.
- `manager/ossec.conf.snippet.xml`: localfile and active-response config snippet.
- `active-response/bin/smart-docker-block.py`: Docker host Active Response using `DOCKER-USER`.
- `tests/*.json`: sample events for `/var/ossec/bin/wazuh-logtest`.

## Install rules/decoders on Wazuh manager

```bash
sudo install -o root -g wazuh -m 0640 siem/wazuh/rules/local_rules.xml /var/ossec/etc/rules/local_rules.xml
sudo install -o root -g wazuh -m 0640 siem/wazuh/decoders/local_decoder.xml /var/ossec/etc/decoders/local_decoder.xml
sudo systemctl restart wazuh-manager
```

Merge the contents of `manager/ossec.conf.snippet.xml` into `/var/ossec/etc/ossec.conf` or adapt your deployment automation to include the localfile/active-response blocks.

## Install Active Response on Docker host

```bash
sudo install -o root -g wazuh -m 0750 siem/wazuh/active-response/bin/smart-docker-block.py /var/ossec/active-response/bin/smart-docker-block.py
sudo systemctl restart wazuh-agent
```

The script blocks in `DOCKER-USER`, not only `INPUT`, because Docker NAT can bypass simple host INPUT blocking.

## Test rule parsing

```bash
/var/ossec/bin/wazuh-logtest
```

Paste files from `siem/wazuh/tests/*.json`.

## Test Active Response in dry-run mode

```bash
SMART_BLOCK_DRY_RUN=true /var/ossec/active-response/bin/smart-docker-block.py < siem/wazuh/tests/sample-active-response.json
```

## Production cautions

- Geo/ASN lookups depend on external reputation data. Treat this as containment, not proof of identity.
- BR residential IP allowlists must be tuned with real telemetry.
- Automatic permanent blocks are not recommended. Use temporary block first, then super_admin review.
- Host-level `DOCKER-USER` blocking requires a Wazuh agent or equivalent privileged runner on the Docker host. A containerized Wazuh Manager alone cannot safely mutate the host firewall without additional privileged configuration.
