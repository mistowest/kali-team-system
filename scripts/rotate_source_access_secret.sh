#!/usr/bin/env bash
set -euo pipefail
SECRET_FILE="${1:-./secrets/source_access_token_secret.txt}"
umask 077
mkdir -p "$(dirname "$SECRET_FILE")"
openssl rand -base64 64 > "$SECRET_FILE"
echo "Rotated source access token secret at $SECRET_FILE"
echo "Restart only the API container to load the new secret:"
echo "  docker compose up -d --no-deps api"
