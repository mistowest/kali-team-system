#!/usr/bin/env python3
"""Generate an expiring signed URL for clean frontend source access.

Example:
  SOURCE_ACCESS_TOKEN_SECRET_FILE=./secrets/source_access_token_secret.txt \
  PUBLIC_BASE_URL=https://example.com \
  python scripts/generate_secure_source_url.py web/static/js/api/client.js --subject gabriel
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path
from urllib.parse import quote


def read_secret() -> str:
    if os.environ.get("SOURCE_ACCESS_TOKEN_SECRET"):
        return os.environ["SOURCE_ACCESS_TOKEN_SECRET"].strip()
    if os.environ.get("SOURCE_ACCESS_TOKEN_SECRET_FILE"):
        return Path(os.environ["SOURCE_ACCESS_TOKEN_SECRET_FILE"]).read_text(encoding="utf-8").strip()
    raise SystemExit("Set SOURCE_ACCESS_TOKEN_SECRET or SOURCE_ACCESS_TOKEN_SECRET_FILE")


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate short-lived secure source URL")
    parser.add_argument("asset_path", help="Allowed clean source path, for example web/static/js/api/client.js")
    parser.add_argument("--ttl", type=int, default=int(os.environ.get("SOURCE_ACCESS_TOKEN_TTL_SECONDS", "300")))
    parser.add_argument("--subject", default=os.environ.get("USER") or "operator")
    parser.add_argument("--base-url", default=os.environ.get("PUBLIC_BASE_URL", "https://seu-site.com"))
    args = parser.parse_args()
    now = int(time.time())
    payload = {
        "iat": now,
        "exp": now + args.ttl,
        "nonce": secrets.token_urlsafe(18),
        "purpose": "source_access",
        "subject": args.subject,
    }
    encoded = b64url(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    sig = b64url(hmac.new(read_secret().encode("utf-8"), encoded.encode("ascii"), hashlib.sha256).digest())
    token = f"{encoded}.{sig}"
    base = args.base_url.rstrip("/")
    print(f"{base}/__source/{quote(args.asset_path.lstrip('/'))}?q={quote(token)}")


if __name__ == "__main__":
    main()
