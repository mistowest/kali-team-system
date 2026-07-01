"""
User service handling user-related business logic.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models.entitlement_model import PremiumEntitlementRedemption
from app.models.history_model import History
from app.models.user_model import User
from app.repo.audit_repo import AuditRepository
from app.repo.role_repo import RoleRepository
from app.repo.user_repo import UserRepository
from app.services.entitlement_service import EntitlementService
from app.security.dependencies import get_user_role_name
from app.utils.validators import VALID_ROLES, validate_plan


INACTIVE_ACCOUNT_STATUSES = {"locked", "suspended", "deleted"}


class UserService:
    """User profile, plan and role management."""

    def __init__(self, user_repo: UserRepository, audit_repo: AuditRepository):
        self.user_repo = user_repo
        self.audit_repo = audit_repo

    @staticmethod
    def _user_snapshot(user: User | None) -> dict:
        if not user:
            return {}
        return {
            "id": str(user.id),
            "tipo_plano": user.tipo_plano,
            "plan_expires_at": user.plan_expires_at.isoformat() if user.plan_expires_at else None,
            "role_id": str(user.role_id),
            "account_status": user.account_status,
            "session_version": int(user.session_version or 0),
            "failed_login_count": int(user.failed_login_count or 0),
            "locked_until": user.locked_until.isoformat() if user.locked_until else None,
            "password_changed_at": user.password_changed_at.isoformat() if user.password_changed_at else None,
            "email_verified_at": user.email_verified_at.isoformat() if user.email_verified_at else None,
        }

    async def get_user(self, user_id: UUID) -> Optional[User]:
        return await self.user_repo.get(user_id)

    async def get_user_by_email(self, email: str) -> Optional[User]:
        return await self.user_repo.get_by_email(email.strip().lower())

    async def get_users(self, skip: int = 0, limit: int = 100, tipo_plano: Optional[str] = None) -> List[User]:
        if tipo_plano:
            validate_plan(tipo_plano)
            return await self.user_repo.get_by_plan(tipo_plano, skip=skip, limit=limit)
        return await self.user_repo.get_multi(skip=skip, limit=limit)

    async def get_users_by_plan(self, tipo_plano: str, skip: int = 0, limit: int = 100) -> List[User]:
        validate_plan(tipo_plano)
        return await self.user_repo.get_by_plan(tipo_plano, skip=skip, limit=limit)

    async def get_watch_history(self, user_id: UUID, skip: int = 0, limit: int = 100) -> list[dict]:
        result = await self.user_repo.session.execute(
            select(History)
            .where(History.usuario_id == user_id)
            .order_by(History.updated_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return [
            {"episodio_id": str(item.episodio_id), "tempo_parada": item.tempo_parada, "atualizado_em": item.atualizado_em}
            for item in result.scalars().all()
        ]

    async def _redeem_premium_entitlement(self, user_id: UUID, entitlement_reference: str, plan: str) -> dict:
        entitlement = EntitlementService.validate(entitlement_reference, expected_user_id=user_id, expected_plan=plan)
        try:
            async with self.user_repo.session.begin_nested():
                self.user_repo.session.add(
                    PremiumEntitlementRedemption(
                        provider=entitlement.provider,
                        external_id=entitlement.external_id,
                        user_id=user_id,
                        plan=entitlement.plan,
                        expires_at=datetime.fromtimestamp(entitlement.expires_at, tz=timezone.utc),
                        reference_hash=entitlement.reference_hash,
                    )
                )
                await self.user_repo.session.flush()
        except IntegrityError as exc:
            raise ValueError("Entitlement has already been redeemed") from exc
        return {"provider": entitlement.provider, "expires_at": entitlement.expires_at}

    async def update_user_plan(
        self,
        user_id: UUID,
        novo_plano: str,
        actor_id: UUID | None = None,
        entitlement_reference: str | None = None,
        change_reason: str | None = None,
    ) -> Optional[User]:
        validate_plan(novo_plano)
        previous = await self.user_repo.get_for_update(user_id)
        if not previous:
            return None
        if previous.account_status in INACTIVE_ACCOUNT_STATUSES:
            raise ValueError("Cannot change plan for inactive or administratively locked accounts")
        old_snapshot = self._user_snapshot(previous)
        entitlement_details = None
        plan_expires_at = None
        if novo_plano == "premium":
            if not entitlement_reference:
                raise ValueError("Premium plan changes require an entitlement reference")
            entitlement_details = await self._redeem_premium_entitlement(user_id, entitlement_reference, novo_plano)
            plan_expires_at = datetime.fromtimestamp(entitlement_details["expires_at"], tz=timezone.utc)
        elif previous.tipo_plano == "premium" and novo_plano == "free" and not change_reason:
            raise ValueError("Downgrades require an explicit reason")

        if previous.tipo_plano == novo_plano and previous.plan_expires_at == plan_expires_at:
            await self.audit_repo.log_security_event(
                event_type="user_plan_change_noop",
                severity="low",
                executing_user=actor_id,
                details={"user_id": str(user_id), "plan": novo_plano, "change_reason": change_reason},
            )
            return previous

        user = await self.user_repo.update(user_id, {"tipo_plano": novo_plano, "plan_expires_at": plan_expires_at, "session_version": int(previous.session_version or 0) + 1})
        if user:
            await self.audit_repo.log_user_change("usuarios", "UPDATE", executing_user=actor_id, old_row=old_snapshot, new_row=self._user_snapshot(user))
            await self.audit_repo.log_security_event(
                event_type="user_plan_changed",
                severity="medium",
                executing_user=actor_id,
                details={
                    "user_id": str(user_id),
                    "old_plan": previous.tipo_plano,
                    "new_plan": novo_plano,
                    "entitlement": entitlement_details,
                    "change_reason": change_reason,
                },
            )
        return user

    async def update_user_role(self, user_id: UUID, role_id: UUID, actor_id: UUID | None = None) -> Optional[User]:
        previous = await self.user_repo.get_for_update(user_id)
        if not previous:
            return None
        if previous.account_status in INACTIVE_ACCOUNT_STATUSES:
            raise ValueError("Cannot change role for inactive or administratively locked accounts")
        old_snapshot = self._user_snapshot(previous)
        if actor_id and user_id == actor_id:
            raise ValueError("Administrators cannot change their own role")

        role_repo = RoleRepository(self.user_repo.session)
        target_role = await role_repo.get(role_id)
        if not target_role or target_role.name not in VALID_ROLES:
            raise ValueError("Invalid target role")

        old_role_name = get_user_role_name(previous)
        if old_role_name == "super_admin" and target_role.name != "super_admin":
            locked_admins = await self.user_repo.lock_users_by_role_id(previous.role_id)
            active_admins = [admin for admin in locked_admins if admin.account_status == "active"]
            if len(active_admins) <= 1:
                raise ValueError("Cannot remove the last active super_admin")

        user = await self.user_repo.update(user_id, {"role_id": role_id, "session_version": int(previous.session_version or 0) + 1})
        if user:
            await self.audit_repo.log_user_change("usuarios", "UPDATE", executing_user=actor_id, old_row=old_snapshot, new_row=self._user_snapshot(user))
            await self.audit_repo.log_security_event(
                event_type="user_role_changed",
                severity="high",
                executing_user=actor_id,
                details={
                    "user_id": str(user_id),
                    "old_role_id": str(previous.role_id),
                    "old_role_name": old_role_name,
                    "new_role_id": str(role_id),
                    "new_role_name": target_role.name,
                },
            )
        return user

    async def revoke_all_sessions(self, user_id: UUID, actor_id: UUID | None = None) -> Optional[User]:
        user = await self.user_repo.get_for_update(user_id)
        if not user:
            return None
        old_snapshot = self._user_snapshot(user)
        updated = await self.user_repo.update(user_id, {"session_version": int(user.session_version or 0) + 1})
        await self.audit_repo.log_user_change("usuarios", "UPDATE", executing_user=actor_id or user_id, old_row=old_snapshot, new_row=self._user_snapshot(updated))
        await self.audit_repo.log_security_event(
            event_type="user_sessions_revoked",
            severity="medium",
            executing_user=actor_id or user_id,
            details={"user_id": str(user_id)},
        )
        return updated

    async def update_account_status(self, user_id: UUID, status: str, actor_id: UUID | None = None, reason: str | None = None) -> Optional[User]:
        if status not in {"active", "locked", "suspended", "deleted"}:
            raise ValueError("Invalid account status")
        reason_clean = (reason or "").strip()
        user = await self.user_repo.get_for_update(user_id)
        if not user:
            return None
        old_status = user.account_status
        if old_status == status:
            await self.audit_repo.log_security_event(
                event_type="user_account_status_noop",
                severity="low",
                executing_user=actor_id,
                details={"user_id": str(user_id), "status": status, "reason": reason_clean},
            )
            return user
        if not reason_clean:
            raise ValueError("Account status changes require an explicit reason")
        if old_status == "deleted" and status != "deleted":
            raise ValueError("Deleted accounts cannot be restored by the generic status endpoint")
        old_snapshot = self._user_snapshot(user)
        old_role_name = get_user_role_name(user)
        if old_role_name == "super_admin" and status in INACTIVE_ACCOUNT_STATUSES:
            locked_admins = await self.user_repo.lock_users_by_role_id(user.role_id)
            remaining_active = [admin for admin in locked_admins if admin.id != user_id and admin.account_status == "active"]
            if not remaining_active:
                raise ValueError("Cannot deactivate the last active super_admin")
        updates = {"account_status": status, "session_version": int(user.session_version or 0) + 1}
        if status == "active":
            updates.update({"failed_login_count": 0, "locked_until": None})
        updated = await self.user_repo.update(user_id, updates)
        await self.audit_repo.log_user_change("usuarios", "UPDATE", executing_user=actor_id, old_row=old_snapshot, new_row=self._user_snapshot(updated))
        await self.audit_repo.log_security_event(
            event_type="user_account_status_changed",
            severity="high" if status in {"suspended", "deleted"} or old_status in {"suspended", "deleted"} else "medium",
            executing_user=actor_id,
            details={"user_id": str(user_id), "old_status": old_status, "new_status": status, "reason": reason_clean},
        )
        return updated
