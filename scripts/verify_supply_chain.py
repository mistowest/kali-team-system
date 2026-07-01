#!/usr/bin/env python3
"""Fail CI when production supply-chain controls are bypassed."""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

REQUIRED_IMAGE_ENV = (
    "PYTHON_BUILDER_IMAGE",
    "PYTHON_RUNTIME_IMAGE",
    "NGINX_IMAGE",
    "POSTGRES_IMAGE",
    "REDIS_IMAGE",
)

REQUIRED_LOCK_PINS = {
    "starlette": "1.3.1",
    "python-jose": "3.5.0",
    "fastapi": "0.138.2",
}

errors: list[str] = []
for name in REQUIRED_IMAGE_ENV:
    value = os.getenv(name, "")
    if "@sha256:" not in value:
        errors.append(f"{name} must be digest-pinned")

root = Path(__file__).resolve().parents[1]
requirements_txt = (root / "requirements.txt").read_text(encoding="utf-8")
if "--require-hashes" not in requirements_txt or "requirements.prod.lock" not in requirements_txt:
    errors.append("requirements.txt must delegate to the hash-checked production lock")

lock_text = (root / "requirements.prod.lock").read_text(encoding="utf-8")
for package, expected in REQUIRED_LOCK_PINS.items():
    if not re.search(rf"^{re.escape(package)}=={re.escape(expected)}\b", lock_text, flags=re.MULTILINE):
        errors.append(f"requirements.prod.lock must pin {package}=={expected}")

if errors:
    for error in errors:
        print(error, file=sys.stderr)
    print("Example image ref: python:3.12.11-slim-bookworm@sha256:<registry-digest>", file=sys.stderr)
    sys.exit(1)
print("Supply-chain checks passed")
