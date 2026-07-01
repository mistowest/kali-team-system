"""Validation for externally issued subscription entitlements."""
from __future__ import annotations

import hashlib
import hmac
import time
from dataclasses import dataclass
from uuid import UUID

from app.config.config import get_settings


@dataclass(frozen=True)
class Entitlement:
    version: str
    provider: str
    external_id: str
    user_id: str
    plan: str
    expires_at: int
    reference_hash: str


class EntitlementService:
    """Validate signed entitlement references from billing/provisioning systems.

    Expected format: v1:<provider>:<external_id>:<user_uuid>:<plan>:<expires_unix>:<hmac_sha256>
    Signature payload: v1:<provider>:<external_id>:<user_uuid>:<plan>:<expires_unix>
    Binding the token to user and plan prevents replay across accounts or plan types.
    """

    @staticmethod
    def reference_hash(reference: str) -> str:
        secret = get_settings().ENTITLEMENT_SIGNING_SECRET.encode("utf-8")
        return hmac.new(secret, reference.encode("utf-8"), hashlib.sha256).hexdigest()

    @staticmethod
    def validate(reference: str, *, expected_user_id: UUID, expected_plan: str) -> Entitlement:
        parts = reference.split(":")
        if len(parts) != 7 or parts[0] != "v1":
            raise ValueError("Invalid entitlement reference")
        version, provider, external_id, user_id, plan, expires_raw, supplied_sig = parts
        if not provider or not external_id or len(provider) > 64 or len(external_id) > 128:
            raise ValueError("Invalid entitlement reference")
        if user_id != str(expected_user_id) or plan != expected_plan:
            raise ValueError("Entitlement reference is not bound to this user and plan")
        try:
            expires_at = int(expires_raw)
        except ValueError as exc:
            raise ValueError("Invalid entitlement reference") from exc
        if expires_at <= int(time.time()):
            raise ValueError("Expired entitlement reference")
        payload = f"{version}:{provider}:{external_id}:{user_id}:{plan}:{expires_at}".encode("utf-8")
        secret = get_settings().ENTITLEMENT_SIGNING_SECRET.encode("utf-8")
        expected = hmac.new(secret, payload, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, supplied_sig):
            raise ValueError("Invalid entitlement reference")
        return Entitlement(
            version=version,
            provider=provider,
            external_id=external_id,
            user_id=user_id,
            plan=plan,
            expires_at=expires_at,
            reference_hash=EntitlementService.reference_hash(reference),
        )
