"""
Authentication service for registration, login, token rotation, email verification,
password changes and logout.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import struct
import secrets
import time
import uuid
import asyncio
from datetime import datetime, timedelta, timezone
from uuid import UUID
from urllib.parse import quote

from jose import JWTError
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from app.config.config import get_settings
from app.repo.audit_repo import AuditRepository
from app.repo.user_repo import UserRepository
from app.repo.token_blacklist_repo import TokenBlacklistRepository
from app.models.user_model import User
from app.models.admin_step_up_challenge_model import AdminStepUpChallenge
from app.security.jwt_handler import (
    ACCESS_TOKEN_TYPE,
    REFRESH_TOKEN_TYPE,
    create_access_token,
    create_refresh_token,
    decode_access_token,
    decode_refresh_token,
)
from app.security.password_handler import get_password_hash, verify_password, DUMMY_PASSWORD_HASH
from app.services.email_delivery_service import EmailDeliveryService, EmailDeliveryUnavailable
from app.services.redis_client import get_redis_client

ACTIVE_ACCOUNT_STATUS = "active"
ADMIN_LOCKED_ACCOUNT_STATUS = "locked"
REFRESH_REPLAY_GRACE_SECONDS = 5


class AuthRateLimitExceeded(ValueError):
    """Raised when the per-account/email authentication rate limit is exceeded."""


class DuplicateRegistrationAttempt(ValueError):
    """Raised when registration targets an existing account without disclosing it to the client."""


class RefreshDuplicateWithinGrace(ValueError):
    """Raised for a duplicate refresh request in the benign race window."""


class AuthService:
    """Authentication-related business logic."""

    _memory_email_attempts: dict[str, list[float]] = {}

    def __init__(self, user_repo: UserRepository, audit_repo: AuditRepository):
        self.user_repo = user_repo
        self.audit_repo = audit_repo
        self.settings = get_settings()
        self.redis = get_redis_client()

    @staticmethod
    def normalize_email(email: str) -> str:
        """Normalize email for consistent lookup."""
        return email.strip().lower()

    @staticmethod
    def email_audit_ref(email: str) -> str:
        """Return keyed, non-enumerable email reference for audit details."""
        settings = get_settings()
        normalized = AuthService.normalize_email(email)
        return hmac.new(settings.AUDIT_HASH_SECRET.encode("utf-8"), normalized.encode("utf-8"), hashlib.sha256).hexdigest()

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    async def _sleep_floor(self, started: float, floor_ms: int) -> None:
        remaining = (max(int(floor_ms), 0) / 1000.0) - (time.monotonic() - started)
        if remaining > 0:
            await asyncio.sleep(remaining)

    def _token_hash(self, token: str, purpose: str) -> str:
        secret_by_purpose = {
            "email": "EMAIL_TOKEN_SECRET",
            "password": "PASSWORD_RESET_SECRET",
            "admin_mfa": "SECRET_KEY",
        }
        secret_name = secret_by_purpose.get(purpose)
        if not secret_name:
            raise ValueError("Unsupported token purpose")
        secret = getattr(self.settings, secret_name).encode("utf-8")
        return hmac.new(secret, token.encode("utf-8"), hashlib.sha256).hexdigest()

    def _generate_secret_token(self, purpose: str) -> tuple[str, str]:
        raw = secrets.token_urlsafe(48)
        return raw, self._token_hash(raw, purpose)

    def _seal_mfa_secret(self, value: str) -> str:
        """Seal a TOTP secret with an HMAC-derived stream and integrity tag.

        This avoids storing the strong-factor seed in plaintext while keeping the
        implementation dependency-free for this lab project. Production should
        use a managed KMS or a vetted envelope-encryption library.
        """
        key = hashlib.sha256((self.settings.SECRET_KEY + ":totp-seal").encode("utf-8")).digest()
        nonce = secrets.token_bytes(16)
        plaintext = value.encode("utf-8")
        stream = bytearray()
        counter = 0
        while len(stream) < len(plaintext):
            stream.extend(hmac.new(key, nonce + struct.pack(">I", counter), hashlib.sha256).digest())
            counter += 1
        ciphertext = bytes(a ^ b for a, b in zip(plaintext, stream))
        tag = hmac.new(key, nonce + ciphertext, hashlib.sha256).digest()
        return base64.urlsafe_b64encode(nonce + tag + ciphertext).decode("ascii")

    def _open_mfa_secret(self, sealed: str) -> str:
        key = hashlib.sha256((self.settings.SECRET_KEY + ":totp-seal").encode("utf-8")).digest()
        blob = base64.urlsafe_b64decode(sealed.encode("ascii"))
        nonce, tag, ciphertext = blob[:16], blob[16:48], blob[48:]
        expected = hmac.new(key, nonce + ciphertext, hashlib.sha256).digest()
        if not hmac.compare_digest(tag, expected):
            raise ValueError("Invalid MFA secret seal")
        stream = bytearray()
        counter = 0
        while len(stream) < len(ciphertext):
            stream.extend(hmac.new(key, nonce + struct.pack(">I", counter), hashlib.sha256).digest())
            counter += 1
        plaintext = bytes(a ^ b for a, b in zip(ciphertext, stream))
        return plaintext.decode("utf-8")

    def _totp_code(self, secret: str, timestep: int | None = None) -> str:
        if timestep is None:
            timestep = int(time.time() // 30)
        key = base64.b32decode(secret.upper() + "=" * ((8 - len(secret) % 8) % 8))
        msg = struct.pack(">Q", timestep)
        digest = hmac.new(key, msg, hashlib.sha1).digest()
        offset = digest[-1] & 0x0F
        binary = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
        return f"{binary % 1_000_000:06d}"

    def _verify_totp(self, secret: str, code: str, window: int = 1) -> int | None:
        """Return the accepted TOTP timestep, or None when invalid."""
        normalized = code.strip().replace(" ", "")
        if not normalized.isdigit() or len(normalized) != 6:
            return None
        current = int(time.time() // 30)
        for drift in range(-window, window + 1):
            step = current + drift
            if hmac.compare_digest(self._totp_code(secret, step), normalized):
                return step
        return None

    def _token_timestamp(self, user: User, attr: str) -> datetime | None:
        value = getattr(user, attr, None)
        if value is None:
            return None
        if isinstance(value, int):
            return datetime.fromtimestamp(value, tz=timezone.utc)
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value

    def _recent_token_time(self, user: User, attr: str, max_age_seconds: int) -> bool:
        value = self._token_timestamp(user, attr)
        if value is None:
            return False
        return (self._now() - value).total_seconds() <= max(max_age_seconds, 1)

    async def begin_strong_admin_mfa_enrollment(self, user: User, client_addr: str | None = None) -> tuple[str, str]:
        """Start TOTP enrollment/rotation only after session-scoped proof.

        Initial enrollment requires a recent admin step-up. Rotation of an
        existing strong factor requires recent strong MFA. This prevents a
        stolen super_admin session from silently registering an attacker-owned
        factor.
        """
        if user.account_status != ACTIVE_ACCOUNT_STATUS:
            raise ValueError("Strong MFA enrollment unavailable")
        if self.settings.EMAIL_VERIFICATION_REQUIRED and user.email_verified_at is None:
            raise ValueError("Verified email required for strong MFA enrollment")
        if user.mfa_enabled:
            if not self._recent_token_time(user, "_strong_mfa_at", self.settings.ADMIN_MFA_MAX_AGE_SECONDS):
                await self.audit_repo.log_security_event(
                    event_type="admin_strong_mfa_rotation_denied",
                    severity="high",
                    executing_user=user.id,
                    client_addr=client_addr or "unknown",
                    details={"reason": "current_strong_mfa_required"},
                )
                raise ValueError("Current strong MFA required before rotation")
        elif self.settings.STRONG_MFA_REQUIRE_STEP_UP_FOR_ENROLLMENT:
            if not self._recent_token_time(user, "_admin_step_up_at", self.settings.ADMIN_MFA_MAX_AGE_SECONDS):
                await self.audit_repo.log_security_event(
                    event_type="admin_strong_mfa_enrollment_denied",
                    severity="high",
                    executing_user=user.id,
                    client_addr=client_addr or "unknown",
                    details={"reason": "admin_step_up_required"},
                )
                raise ValueError("Admin step-up required before strong MFA enrollment")
        secret = base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")
        sealed = self._seal_mfa_secret(secret)
        await self.user_repo.update(
            user.id,
            {
                "mfa_totp_pending_secret_enc": sealed,
                "strong_mfa_failed_attempts": 0,
                "strong_mfa_locked_until": None,
            },
        )
        issuer = quote(self.settings.APP_NAME, safe="")
        account = quote(user.email, safe="")
        otpauth = f"otpauth://totp/{issuer}:{account}?secret={secret}&issuer={issuer}&algorithm=SHA1&digits=6&period=30"
        await self.audit_repo.log_security_event(
            event_type="admin_strong_mfa_enrollment_started",
            severity="high",
            executing_user=user.id,
            client_addr=client_addr or "unknown",
            details={"user_id": str(user.id), "method": "totp", "rotation": bool(user.mfa_enabled)},
        )
        return secret, otpauth

    async def verify_strong_admin_mfa(self, user: User, code: str, client_addr: str | None = None) -> bool:
        locked_user = await self.user_repo.get_for_update(user.id)
        if not locked_user:
            return False
        now = self._now()
        locked_until = locked_user.strong_mfa_locked_until
        if locked_until and locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        if locked_until and locked_until > now:
            await self.audit_repo.log_security_event(
                event_type="admin_strong_mfa_locked",
                severity="high",
                executing_user=locked_user.id,
                client_addr=client_addr or "unknown",
                details={"locked_until": locked_until.isoformat()},
            )
            return False
        sealed = locked_user.mfa_totp_pending_secret_enc or locked_user.mfa_totp_secret_enc
        if not sealed:
            return False
        # Pending enrollment needs prior admin step-up. Rotation needs current strong MFA on the session.
        if locked_user.mfa_totp_pending_secret_enc and not locked_user.mfa_enabled:
            if self.settings.STRONG_MFA_REQUIRE_STEP_UP_FOR_ENROLLMENT and not self._recent_token_time(user, "_admin_step_up_at", self.settings.ADMIN_MFA_MAX_AGE_SECONDS):
                return False
        if locked_user.mfa_totp_pending_secret_enc and locked_user.mfa_enabled:
            if not self._recent_token_time(user, "_strong_mfa_at", self.settings.ADMIN_MFA_MAX_AGE_SECONDS):
                return False
        try:
            secret = self._open_mfa_secret(sealed)
        except ValueError:
            return False
        accepted_step = self._verify_totp(secret, code)
        if accepted_step is None or (locked_user.strong_mfa_last_used_timestep is not None and accepted_step <= int(locked_user.strong_mfa_last_used_timestep)):
            attempts = int(locked_user.strong_mfa_failed_attempts or 0) + 1
            updates = {"strong_mfa_failed_attempts": attempts}
            max_attempts = max(int(self.settings.STRONG_MFA_MAX_ATTEMPTS), 1)
            event_type = "admin_strong_mfa_failed"
            severity = "high"
            details = {"user_id": str(locked_user.id), "failed_attempts": attempts, "max_attempts": max_attempts}
            if attempts >= max_attempts:
                updates["strong_mfa_locked_until"] = now + timedelta(minutes=self.settings.STRONG_MFA_LOCKOUT_MINUTES)
                updates["mfa_totp_pending_secret_enc"] = None
                event_type = "admin_strong_mfa_locked"
                details["action"] = "strong_mfa_temporarily_locked"
            await self.user_repo.update(locked_user.id, updates)
            await self.audit_repo.log_security_event(event_type=event_type, severity=severity, executing_user=locked_user.id, client_addr=client_addr or "unknown", details=details)
            return False
        updates = {
            "mfa_enabled": True,
            "mfa_verified_at": now,
            "mfa_enrolled_at": locked_user.mfa_enrolled_at or now,
            "strong_mfa_failed_attempts": 0,
            "strong_mfa_locked_until": None,
            "strong_mfa_last_used_timestep": accepted_step,
        }
        if locked_user.mfa_totp_pending_secret_enc:
            updates["mfa_totp_secret_enc"] = locked_user.mfa_totp_pending_secret_enc
            updates["mfa_totp_pending_secret_enc"] = None
            updates["session_version"] = int(locked_user.session_version or 0) + 1
        await self.user_repo.update(locked_user.id, updates)
        await self.audit_repo.log_security_event(
            event_type="admin_strong_mfa_verified",
            severity="high",
            executing_user=locked_user.id,
            client_addr=client_addr or "unknown",
            details={"user_id": str(locked_user.id), "method": "totp", "timestep": accepted_step},
        )
        return True

    async def commit_security_side_effects(self) -> None:
        """Durably persist auth side effects before raising controlled 401/403 responses."""
        await self.user_repo.session.commit()

    async def _check_email_rate_limit(self, normalized_email: str) -> None:
        key = self.email_audit_ref(normalized_email)
        limit = self.settings.AUTH_EMAIL_RATE_LIMIT_PER_MINUTE
        if self.redis is not None:
            redis_key = f"auth-email-rate:{key}"
            try:
                count = await self.redis.incr(redis_key)
                if count == 1:
                    await self.redis.expire(redis_key, 60)
                if int(count) > limit:
                    raise AuthRateLimitExceeded("Too many authentication attempts")
                return
            except AuthRateLimitExceeded:
                raise
            except Exception as exc:
                if self.settings.REQUIRE_REDIS_RATE_LIMIT or self.settings.is_production_like:
                    raise AuthRateLimitExceeded("Authentication rate limit backend unavailable") from exc
        now = time.time()
        bucket = [ts for ts in self._memory_email_attempts.get(key, []) if now - ts < 60]
        if len(bucket) >= limit:
            self._memory_email_attempts[key] = bucket
            raise AuthRateLimitExceeded("Too many authentication attempts")
        bucket.append(now)
        self._memory_email_attempts[key] = bucket

    def _is_account_usable(self, user: User) -> bool:
        now = self._now()
        if user.account_status != ACTIVE_ACCOUNT_STATUS:
            return False
        if user.locked_until and user.locked_until > now:
            return False
        if self.settings.EMAIL_VERIFICATION_REQUIRED and user.email_verified_at is None:
            return False
        return True

    async def _record_failed_login(self, user: User | None, normalized_email: str, client_addr: str | None) -> None:
        details = {"email_ref": self.email_audit_ref(normalized_email), "reason": "invalid_credentials"}
        if user:
            _, locked = await self.user_repo.record_failed_login_atomic(
                user.id,
                max_failures=self.settings.LOGIN_MAX_FAILURES,
                locked_until=self._now() + timedelta(minutes=self.settings.LOGIN_LOCKOUT_MINUTES),
            )
            if locked:
                details["reason"] = "account_temporarily_locked"

        await self.audit_repo.log_security_event(
            event_type="login_failed",
            severity="medium",
            executing_user=user.id if user else None,
            client_addr=client_addr or "unknown",
            details=details,
        )

    async def _record_successful_login(self, user: User, client_addr: str | None) -> None:
        await self.user_repo.update(user.id, {"failed_login_count": 0, "locked_until": None})
        await self.audit_repo.log_security_event(
            event_type="login_success",
            severity="low",
            executing_user=user.id,
            client_addr=client_addr or "unknown",
            details={"user_id": str(user.id)},
        )

    async def register_user(self, email: str, password: str, role_id: UUID | None = None, client_addr: str | None = None) -> User:
        """Register a user with the default free_user role."""
        started = time.monotonic()
        from app.repo.role_repo import RoleRepository

        normalized_email = self.normalize_email(email)
        existing_user = await self.user_repo.get_by_email(normalized_email)
        if existing_user:
            # Equalize the duplicate-registration path with the normal creation
            # path enough to reduce account-enumeration timing signal. The
            # result is discarded and rate limits still bound CPU exposure.
            get_password_hash(password)
            await self.audit_repo.log_security_event(
                event_type="duplicate_registration_attempt",
                severity="medium",
                client_addr=client_addr or "unknown",
                details={"email_ref": self.email_audit_ref(normalized_email)},
            )
            await self._sleep_floor(started, self.settings.REGISTRATION_MIN_RESPONSE_MS + 250 + secrets.randbelow(250))
            raise DuplicateRegistrationAttempt("Registration could not be completed")

        if role_id is None:
            role_repo = RoleRepository(self.user_repo.session)
            free_user_role = await role_repo.get_by_name("free_user")
            if free_user_role is None:
                raise ValueError("Registration temporarily unavailable")
            role_id = free_user_role.id

        try:
            async with self.user_repo.session.begin_nested():
                user = await self.user_repo.create(
                    {
                        "email_normalized": normalized_email,
                        "senha_hash": get_password_hash(password),
                        "role_id": role_id,
                        "tipo_plano": "free",
                        "account_status": ACTIVE_ACCOUNT_STATUS,
                        "failed_login_count": 0,
                        "session_version": 1,
                        "password_changed_at": self._now(),
                        "email_verification_token_hash": None,
                        "email_verification_sent_at": None,
                        "email_verified_at": None if self.settings.EMAIL_VERIFICATION_REQUIRED else self._now(),
                    }
                )
        except IntegrityError as exc:
            raise ValueError("Registration could not be completed") from exc

        await self.audit_repo.log_security_event(
            event_type="user_registration",
            severity="low",
            executing_user=user.id,
            client_addr=client_addr or "unknown",
            details={"user_id": str(user.id), "verification_pending": self.settings.EMAIL_VERIFICATION_REQUIRED},
        )
        if self.settings.EMAIL_VERIFICATION_REQUIRED:
            try:
                await EmailDeliveryService(self.user_repo.session).queue_email_verification(user_id=user.id, to_email=user.email)
            except EmailDeliveryUnavailable as exc:
                await self.audit_repo.log_security_event_durable(
                    event_type="email_verification_delivery_failed",
                    severity="high",
                    executing_user=None,
                    client_addr=client_addr or "unknown",
                    details={"rolled_back_user_id": str(user.id), "action": "registration_rolled_back"},
                )
                raise ValueError("Registration could not be completed") from exc
        await self._sleep_floor(started, self.settings.REGISTRATION_MIN_RESPONSE_MS + 250 + secrets.randbelow(250))
        return user

    async def authenticate_user(self, email: str, password: str, client_addr: str | None = None) -> User | None:
        """Return authenticated user or None without disclosing which field failed."""
        normalized_email = self.normalize_email(email)
        await self._check_email_rate_limit(normalized_email)
        user = await self.user_repo.get_by_email(normalized_email)

        stored_hash = user.senha_hash if user else DUMMY_PASSWORD_HASH
        password_ok = verify_password(password, stored_hash)
        if not user or not password_ok:
            await self._record_failed_login(user, normalized_email, client_addr)
            return None

        if not self._is_account_usable(user):
            await self.audit_repo.log_security_event(
                event_type="login_blocked",
                severity="medium",
                executing_user=user.id,
                client_addr=client_addr or "unknown",
                details={"user_id": str(user.id), "account_status": user.account_status, "email_verified": user.email_verified_at is not None},
            )
            return None

        await self._record_successful_login(user, client_addr)
        refreshed_user = await self.user_repo.get(user.id)
        return refreshed_user or user

    async def create_tokens(
        self,
        user: User,
        *,
        session_id: str | None = None,
        auth_time: datetime | int | None = None,
        admin_step_up_at: datetime | int | None = None,
        strong_mfa_at: datetime | int | None = None,
    ) -> dict[str, str]:
        """Create a fresh access/refresh token pair scoped to one logical session."""
        role_name = user.role.name if getattr(user, "role", None) else "free_user"
        session_version = int(user.session_version or 0)
        sid = session_id or uuid.uuid4().hex
        auth_time = auth_time or self._now()
        access_token = create_access_token(
            subject=str(user.id),
            role=role_name,
            tipo_plano=user.tipo_plano,
            session_version=session_version,
            session_id=sid,
            auth_time=auth_time,
            admin_step_up_at=admin_step_up_at,
            strong_mfa_at=strong_mfa_at,
        )
        refresh_token = create_refresh_token(subject=str(user.id), session_version=session_version, session_id=sid, auth_time=auth_time)
        return {"access_token": access_token, "refresh_token": refresh_token, "session_id": sid}

    async def create_step_up_access_token(self, user: User, *, admin_step_up_at: datetime | None = None) -> str:
        """Create a replacement access token carrying session-scoped admin step-up state."""
        role_name = user.role.name if getattr(user, "role", None) else "free_user"
        sid = getattr(user, "_auth_session_id", None)
        auth_time = getattr(user, "_auth_time", None)
        strong_mfa_at = getattr(user, "_strong_mfa_at", None)
        if not sid or not auth_time:
            raise ValueError("Current session metadata missing")
        return create_access_token(
            subject=str(user.id),
            role=role_name,
            tipo_plano=user.tipo_plano,
            session_version=int(user.session_version or 0),
            session_id=sid,
            auth_time=auth_time,
            admin_step_up_at=admin_step_up_at or self._now(),
            strong_mfa_at=strong_mfa_at,
        )

    async def create_strong_mfa_access_token(self, user: User, *, strong_mfa_at: datetime | None = None) -> str:
        """Create a replacement access token carrying session-scoped strong MFA state."""
        role_name = user.role.name if getattr(user, "role", None) else "free_user"
        sid = getattr(user, "_auth_session_id", None)
        auth_time = getattr(user, "_auth_time", None)
        admin_step_up_at = getattr(user, "_admin_step_up_at", None)
        if not sid or not auth_time:
            raise ValueError("Current session metadata missing")
        return create_access_token(
            subject=str(user.id),
            role=role_name,
            tipo_plano=user.tipo_plano,
            session_version=int(user.session_version or 0),
            session_id=sid,
            auth_time=auth_time,
            admin_step_up_at=admin_step_up_at,
            strong_mfa_at=strong_mfa_at or self._now(),
        )

    async def refresh_token(self, refresh_token: str, client_addr: str | None = None) -> dict[str, str]:
        """Atomically rotate refresh token and return a new access/refresh pair."""
        try:
            payload = decode_refresh_token(refresh_token)
            jti = payload.get("jti")
            exp = payload.get("exp")
            user_id = payload.get("sub")
            token_session_version_raw = payload.get("sv")
            session_id = payload.get("sid") or uuid.uuid4().hex
            auth_time = payload.get("auth_time") or payload.get("iat")
            if not jti or not user_id or token_session_version_raw is None:
                raise ValueError("Invalid refresh token")
            token_session_version = int(token_session_version_raw)
        except (JWTError, ValueError) as exc:
            raise ValueError("Invalid refresh token") from exc

        token_repo = TokenBlacklistRepository(self.user_repo.session)
        revoked = await token_repo.revoke(jti=jti, exp=exp, token_type=REFRESH_TOKEN_TYPE, subject=user_id)
        try:
            parsed_user_id = UUID(user_id)
        except ValueError as exc:
            raise ValueError("Invalid refresh token") from exc

        if not revoked:
            token_expires_at = datetime.fromtimestamp(exp, tz=timezone.utc) if exp else None
            if token_expires_at and token_expires_at <= datetime.now(timezone.utc):
                await self.audit_repo.log_security_event(
                    event_type="expired_refresh_rejected",
                    severity="low",
                    executing_user=parsed_user_id,
                    client_addr=client_addr or "unknown",
                    details={"subject": user_id, "jti": jti},
                )
                raise ValueError("Invalid refresh token")
            existing_revocation = await token_repo.get_active_revocation(jti)
            created_at = getattr(existing_revocation, "created_at", None) if existing_revocation else None
            if created_at and created_at.tzinfo is None:
                created_at = created_at.replace(tzinfo=timezone.utc)
            within_grace = bool(created_at and datetime.now(timezone.utc) - created_at <= timedelta(seconds=REFRESH_REPLAY_GRACE_SECONDS))
            if within_grace:
                await self.audit_repo.log_security_event(
                    event_type="refresh_duplicate_within_grace",
                    severity="medium",
                    executing_user=parsed_user_id,
                    client_addr=client_addr or "unknown",
                    details={"subject": user_id, "jti": jti, "action": "duplicate_rejected_without_cookie_clear"},
                )
                raise RefreshDuplicateWithinGrace("Refresh already rotated")
            replay_user = await self.user_repo.get_for_update(parsed_user_id)
            if replay_user:
                await self.user_repo.update(replay_user.id, {"session_version": int(replay_user.session_version or 0) + 1})
            await self.audit_repo.log_security_event(
                event_type="refresh_replay_detected_sessions_revoked",
                severity="high",
                executing_user=parsed_user_id if replay_user else None,
                client_addr=client_addr or "unknown",
                details={"subject": user_id, "jti": jti, "action": "session_version_incremented" if replay_user else "subject_not_found"},
            )
            raise ValueError("Invalid refresh token")

        user = await self.user_repo.get(parsed_user_id)
        if not user or not self._is_account_usable(user) or int(user.session_version or 0) != token_session_version:
            raise ValueError("Invalid refresh token")

        new_tokens = await self.create_tokens(user, session_id=str(session_id), auth_time=auth_time)
        await self.audit_repo.log_security_event(
            event_type="token_refresh",
            severity="low",
            executing_user=user.id,
            client_addr=client_addr or "unknown",
            details={"user_id": str(user.id), "revoked_jti": jti},
        )
        return new_tokens

    async def revoke_access_token(self, access_token: str | None) -> None:
        if not access_token:
            return
        try:
            payload = decode_access_token(access_token)
        except JWTError:
            return
        jti = payload.get("jti")
        if not jti:
            return
        await TokenBlacklistRepository(self.user_repo.session).revoke(jti=jti, exp=payload.get("exp"), token_type=ACCESS_TOKEN_TYPE, subject=payload.get("sub"))

    async def logout_user(self, refresh_token: str | None = None, access_token: str | None = None, client_addr: str | None = None) -> None:
        """Revoke supplied browser/API session tokens."""
        user_id = None
        refresh_jti = None
        if refresh_token:
            try:
                payload = decode_refresh_token(refresh_token)
                user_id = payload.get("sub")
                refresh_jti = payload.get("jti")
                if refresh_jti:
                    await TokenBlacklistRepository(self.user_repo.session).revoke(jti=refresh_jti, exp=payload.get("exp"), token_type=REFRESH_TOKEN_TYPE, subject=user_id)
            except JWTError:
                pass

        await self.revoke_access_token(access_token)

        if user_id:
            await self.audit_repo.log_security_event(
                event_type="user_logout",
                severity="low",
                executing_user=UUID(user_id),
                client_addr=client_addr or "unknown",
                details={"user_id": user_id, "revoked_refresh_jti": refresh_jti},
            )

    async def verify_email(self, token: str, client_addr: str | None = None) -> bool:
        token_hash = self._token_hash(token, "email")
        user = await self.user_repo.get_by_token_hash("email_verification_token_hash", token_hash)
        if not user:
            await self.audit_repo.log_security_event(event_type="email_verification_failed", severity="medium", client_addr=client_addr or "unknown", details={"reason": "invalid_or_expired_token"})
            return False
        sent_at = user.email_verification_sent_at
        if sent_at and sent_at + timedelta(hours=self.settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS) < self._now():
            await self.user_repo.update(user.id, {"email_verification_token_hash": None, "email_verification_sent_at": None})
            await self.audit_repo.log_security_event(
                event_type="email_verification_failed",
                severity="medium",
                executing_user=user.id,
                client_addr=client_addr or "unknown",
                details={"reason": "expired_token", "action": "verification_token_cleared"},
            )
            return False
        await self.user_repo.update(user.id, {"email_verified_at": self._now(), "email_verification_token_hash": None, "session_version": int(user.session_version or 0) + 1})
        await self.audit_repo.log_security_event(event_type="email_verified", severity="low", executing_user=user.id, client_addr=client_addr or "unknown", details={"user_id": str(user.id)})
        return True

    async def resend_email_verification(self, email: str, client_addr: str | None = None) -> None:
        """Generic resend flow for accounts that are active but not verified."""
        started = time.monotonic()
        normalized_email = self.normalize_email(email)
        await self._check_email_rate_limit(normalized_email)
        user = await self.user_repo.get_by_email_for_update(normalized_email)
        queued = False
        if user and user.account_status == ACTIVE_ACCOUNT_STATUS and user.email_verified_at is None:
            try:
                await EmailDeliveryService(self.user_repo.session).queue_email_verification(user_id=user.id, to_email=user.email)
                queued = True
            except EmailDeliveryUnavailable:
                queued = False
        await self.audit_repo.log_security_event(
            event_type="email_verification_resend_requested",
            severity="medium",
            executing_user=user.id if user else None,
            client_addr=client_addr or "unknown",
            details={"email_ref": self.email_audit_ref(normalized_email), "queued": queued},
        )
        await self._sleep_floor(started, self.settings.PASSWORD_RESET_MIN_RESPONSE_MS + 250 + secrets.randbelow(250))

    async def request_password_reset(self, email: str, client_addr: str | None = None) -> None:
        started = time.monotonic()
        normalized_email = self.normalize_email(email)
        await self._check_email_rate_limit(normalized_email)
        user = await self.user_repo.get_by_email_for_update(normalized_email)
        eligible = bool(user and user.account_status == ACTIVE_ACCOUNT_STATUS and (not self.settings.EMAIL_VERIFICATION_REQUIRED or user.email_verified_at is not None))
        delivery_status = "not_applicable"
        token_active = False
        email_service = EmailDeliveryService(self.user_repo.session)
        try:
            if eligible and user and (not self.settings.EMAIL_VERIFICATION_REQUIRED or user.email_verified_at is not None):
                await email_service.queue_password_reset(user_id=user.id, to_email=user.email)
                token_active = False
                delivery_status = "queued_pending_delivery"
            else:
                # Do not touch SMTP for ineligible requests. Security-token email
                # delivery is post-commit and outside the request, so this keeps
                # existent and nonexistent accounts in the same response-time class.
                delivery_status = "not_applicable"
        except EmailDeliveryUnavailable:
            if eligible and user:
                await self.user_repo.update(
                    user.id,
                    {
                        "password_reset_token_hash": None,
                        "password_reset_expires_at": None,
                    },
                )
                token_active = False
                delivery_status = "failed"
                await self.audit_repo.log_security_event(
                    event_type="password_reset_delivery_failed",
                    severity="high",
                    executing_user=user.id,
                    client_addr=client_addr or "unknown",
                    details={"user_id": str(user.id), "action": "reset_token_cleared", "token_active": False},
                )
            else:
                delivery_status = "probe_failed"
        await self.audit_repo.log_security_event(
            event_type="password_reset_requested",
            severity="medium",
            executing_user=user.id if user else None,
            client_addr=client_addr or "unknown",
            details={
                "email_ref": self.email_audit_ref(normalized_email),
                "eligible": eligible,
                "delivery_status": delivery_status,
                "token_active": token_active,
            },
        )
        floor_ms = max(int(self.settings.PASSWORD_RESET_MIN_RESPONSE_MS), 0)
        remaining = (floor_ms / 1000.0) - (time.monotonic() - started)
        if remaining > 0:
            await asyncio.sleep(remaining)

    async def request_admin_mfa_challenge(self, user: User, client_addr: str | None = None) -> None:
        if user.account_status != ACTIVE_ACCOUNT_STATUS:
            raise ValueError("Admin step-up unavailable")
        if self.settings.EMAIL_VERIFICATION_REQUIRED and user.email_verified_at is None:
            raise ValueError("Verified email required for admin step-up")
        session_id = getattr(user, "_auth_session_id", None)
        if not session_id:
            raise ValueError("Current session metadata missing")

        locked_user = await self.user_repo.get_for_update(user.id)
        if not locked_user:
            raise ValueError("Admin step-up unavailable")
        now = self._now()
        cooldown_seconds = max(int(self.settings.ADMIN_MFA_CHALLENGE_COOLDOWN_SECONDS), 0)

        result = await self.user_repo.session.execute(
            select(AdminStepUpChallenge)
            .where(
                AdminStepUpChallenge.user_id == locked_user.id,
                AdminStepUpChallenge.session_id == str(session_id),
                AdminStepUpChallenge.status.in_(["pending", "sent", "locked"]),
                AdminStepUpChallenge.consumed_at.is_(None),
            )
            .order_by(AdminStepUpChallenge.requested_at.desc())
            .with_for_update()
            .limit(1)
        )
        existing = result.scalar_one_or_none()
        if existing:
            locked_until = existing.locked_until
            if locked_until and locked_until.tzinfo is None:
                locked_until = locked_until.replace(tzinfo=timezone.utc)
            if locked_until and locked_until > now:
                await self.audit_repo.log_security_event(
                    event_type="admin_step_up_challenge_rate_limited",
                    severity="high",
                    executing_user=locked_user.id,
                    client_addr=client_addr or "unknown",
                    details={"user_id": str(locked_user.id), "session_id": str(session_id), "locked_until": locked_until.isoformat()},
                )
                raise ValueError("Admin step-up challenge temporarily locked")
            requested_at = existing.requested_at
            if requested_at.tzinfo is None:
                requested_at = requested_at.replace(tzinfo=timezone.utc)
            expires_at = existing.expires_at
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if existing.status in {"pending", "sent"} and expires_at > now and (now - requested_at).total_seconds() < cooldown_seconds:
                await self.audit_repo.log_security_event(
                    event_type="admin_step_up_challenge_reissue_blocked",
                    severity="medium",
                    executing_user=locked_user.id,
                    client_addr=client_addr or "unknown",
                    details={"user_id": str(locked_user.id), "session_id": str(session_id), "action": "active_session_challenge_not_reissued"},
                )
                return
            existing.status = "superseded"

        challenge = AdminStepUpChallenge(
            user_id=locked_user.id,
            session_id=str(session_id),
            requested_at=now,
            expires_at=now + timedelta(minutes=self.settings.ADMIN_MFA_CHALLENGE_EXPIRE_MINUTES),
            failed_attempts=0,
            status="pending",
        )
        self.user_repo.session.add(challenge)
        await self.user_repo.session.flush()
        await EmailDeliveryService(self.user_repo.session).queue_admin_mfa_code(user_id=locked_user.id, to_email=locked_user.email, session_id=str(session_id), challenge_id=challenge.id, challenge_expires_at=challenge.expires_at)
        await self.audit_repo.log_security_event(
            event_type="admin_step_up_challenge_requested",
            severity="medium",
            executing_user=locked_user.id,
            client_addr=client_addr or "unknown",
            details={"user_id": str(locked_user.id), "session_id": str(session_id), "challenge_id": str(challenge.id)},
        )

    async def verify_admin_mfa_challenge(self, user: User, code: str, client_addr: str | None = None) -> bool:
        current_session_id = getattr(user, "_auth_session_id", None)
        if not current_session_id:
            return False
        result = await self.user_repo.session.execute(
            select(AdminStepUpChallenge)
            .where(
                AdminStepUpChallenge.user_id == user.id,
                AdminStepUpChallenge.session_id == str(current_session_id),
                AdminStepUpChallenge.status.in_(["sent", "locked"]),
                AdminStepUpChallenge.consumed_at.is_(None),
            )
            .order_by(AdminStepUpChallenge.requested_at.desc())
            .with_for_update()
            .limit(1)
        )
        challenge = result.scalar_one_or_none()
        if not challenge or not challenge.challenge_hash:
            return False
        now = self._now()
        locked_until = challenge.locked_until
        if locked_until and locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        if locked_until and locked_until > now:
            return False
        expires_at = challenge.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at < now:
            challenge.status = "expired"
            return False
        supplied_hash = self._token_hash(code.strip(), "admin_mfa")
        if not hmac.compare_digest(supplied_hash, challenge.challenge_hash):
            challenge.failed_attempts = int(challenge.failed_attempts or 0) + 1
            max_attempts = max(int(self.settings.ADMIN_MFA_MAX_ATTEMPTS), 1)
            event_type = "admin_mfa_challenge_failed"
            severity = "medium"
            details = {"user_id": str(user.id), "session_id": str(current_session_id), "failed_attempts": challenge.failed_attempts, "max_attempts": max_attempts}
            if challenge.failed_attempts >= max_attempts:
                challenge.status = "locked"
                challenge.challenge_hash = None
                challenge.locked_until = now + timedelta(minutes=self.settings.ADMIN_MFA_CHALLENGE_LOCKOUT_MINUTES)
                event_type = "admin_mfa_challenge_locked"
                severity = "high"
                details["action"] = "challenge_invalidated"
            await self.audit_repo.log_security_event(event_type=event_type, severity=severity, executing_user=user.id, client_addr=client_addr or "unknown", details=details)
            return False
        challenge.status = "consumed"
        challenge.consumed_at = now
        challenge.challenge_hash = None
        await self.audit_repo.log_security_event(
            event_type="admin_step_up_challenge_verified",
            severity="high",
            executing_user=user.id,
            client_addr=client_addr or "unknown",
            details={"user_id": str(user.id), "session_id": str(current_session_id), "challenge_id": str(challenge.id)},
        )
        return True

    async def confirm_password_reset(self, token: str, new_password: str, client_addr: str | None = None) -> bool:
        token_hash = self._token_hash(token, "password")
        user = await self.user_repo.get_by_token_hash("password_reset_token_hash", token_hash)
        if not user:
            await self.audit_repo.log_security_event(event_type="password_reset_failed", severity="medium", client_addr=client_addr or "unknown", details={"reason": "invalid_token"})
            return False
        if not user.password_reset_expires_at or user.password_reset_expires_at < self._now():
            await self.user_repo.update(user.id, {"password_reset_token_hash": None, "password_reset_expires_at": None})
            await self.audit_repo.log_security_event(
                event_type="password_reset_failed",
                severity="medium",
                executing_user=user.id,
                client_addr=client_addr or "unknown",
                details={"reason": "expired_token", "action": "reset_token_cleared"},
            )
            return False
        if user.account_status != ACTIVE_ACCOUNT_STATUS:
            await self.audit_repo.log_security_event(
                event_type="password_reset_blocked",
                severity="high",
                executing_user=user.id,
                client_addr=client_addr or "unknown",
                details={"user_id": str(user.id), "account_status": user.account_status},
            )
            return False
        updates = {
            "senha_hash": get_password_hash(new_password),
            "password_changed_at": self._now(),
            "password_reset_token_hash": None,
            "password_reset_expires_at": None,
            "failed_login_count": 0,
            "locked_until": None,
            "session_version": int(user.session_version or 0) + 1,
        }
        await self.user_repo.update(user.id, updates)
        await self.audit_repo.log_security_event(event_type="password_reset_completed", severity="high", executing_user=user.id, client_addr=client_addr or "unknown", details={"user_id": str(user.id)})
        return True

    async def change_password(self, user: User, current_password: str, new_password: str, client_addr: str | None = None) -> bool:
        locked_user = await self.user_repo.get_for_update(user.id)
        if not locked_user or not verify_password(current_password, locked_user.senha_hash):
            await self.audit_repo.log_security_event(event_type="password_change_failed", severity="medium", executing_user=user.id, client_addr=client_addr or "unknown", details={"user_id": str(user.id)})
            return False
        await self.user_repo.update(locked_user.id, {
            "senha_hash": get_password_hash(new_password),
            "password_changed_at": self._now(),
            "session_version": int(locked_user.session_version or 0) + 1,
        })
        await self.audit_repo.log_security_event(event_type="password_changed", severity="high", executing_user=user.id, client_addr=client_addr or "unknown", details={"user_id": str(user.id)})
        return True
