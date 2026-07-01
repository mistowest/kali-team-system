"""One-time secure bootstrap for the first super_admin.

Usage example:
  BOOTSTRAP_SECRET=... BOOTSTRAP_TOKEN=... \
  BOOTSTRAP_SUPER_ADMIN_EMAIL=admin@example.com \
  BOOTSTRAP_SUPER_ADMIN_PASSWORD='long-random-password' \
  python -m app.cli.bootstrap_super_admin

The command refuses to run unless BOOTSTRAP_TOKEN matches BOOTSTRAP_SECRET and
there is no active super_admin already present.
"""
from __future__ import annotations

import asyncio
import hmac
import os
from datetime import datetime, timezone

from app.db.session import AsyncSessionLocal
from app.repo.audit_repo import AuditRepository
from app.repo.role_repo import RoleRepository
from app.repo.user_repo import UserRepository
from app.security.password_handler import get_password_hash
from app.utils.validators import validate_password_strength


async def main() -> None:
    bootstrap_secret = os.environ.get("BOOTSTRAP_SECRET", "")
    supplied_token = os.environ.get("BOOTSTRAP_TOKEN", "")
    email = os.environ.get("BOOTSTRAP_SUPER_ADMIN_EMAIL", "").strip().lower()
    password = os.environ.get("BOOTSTRAP_SUPER_ADMIN_PASSWORD", "")

    if not bootstrap_secret or not supplied_token or not hmac.compare_digest(bootstrap_secret, supplied_token):
        raise SystemExit("Invalid bootstrap token")
    if not email or not password:
        raise SystemExit("BOOTSTRAP_SUPER_ADMIN_EMAIL and BOOTSTRAP_SUPER_ADMIN_PASSWORD are required")
    validate_password_strength(password)

    async with AsyncSessionLocal() as session:
        user_repo = UserRepository(session)
        role_repo = RoleRepository(session)
        audit_repo = AuditRepository(session)
        super_role = await role_repo.get_by_name("super_admin")
        if super_role is None:
            raise SystemExit("super_admin role not found. Run migrations first.")
        existing_admins = await user_repo.lock_users_by_role_id(super_role.id)
        if any(user.account_status == "active" for user in existing_admins):
            raise SystemExit("An active super_admin already exists")
        if await user_repo.get_by_email(email):
            raise SystemExit("Bootstrap email already exists")
        now = datetime.now(timezone.utc)
        user = await user_repo.create({
            "email_normalized": email,
            "senha_hash": get_password_hash(password),
            "role_id": super_role.id,
            "tipo_plano": "free",
            "account_status": "active",
            "failed_login_count": 0,
            "session_version": 1,
            "email_verified_at": now,
            "password_changed_at": now,
            "last_authenticated_at": now,
        })
        await audit_repo.log_security_event(
            event_type="bootstrap_super_admin_created",
            severity="critical",
            executing_user=user.id,
            client_addr="bootstrap-cli",
            details={"user_id": str(user.id), "email_verified_by_bootstrap": True},
        )
        await session.commit()
        print("super_admin bootstrap completed")


if __name__ == "__main__":
    asyncio.run(main())
