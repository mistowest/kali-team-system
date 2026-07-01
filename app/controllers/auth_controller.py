"""
Auth controller handling authentication-related HTTP endpoints.
"""
from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, OAuth2PasswordRequestForm
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.config import get_settings
from app.db.session import get_db_session
from app.middleware.rate_limit_middleware import RateLimitMiddleware
from app.middleware.csrf_middleware import make_csrf_token
from app.security.cookies import (
    access_cookie_name,
    refresh_cookie_name,
    csrf_cookie_name,
    HOST_ACCESS_COOKIE,
    HOST_REFRESH_COOKIE,
    HOST_CSRF_COOKIE,
    LEGACY_ACCESS_COOKIE,
    LEGACY_REFRESH_COOKIE,
    LEGACY_CSRF_COOKIE,
    get_cookie_any,
    get_cookie_strict,
)
from app.models.schemas.auth_schemas import (
    EmailVerificationConfirm,
    EmailVerificationResendRequest,
    GenericAuthMessage,
    HTTPErrorResponse,
    LogoutResponse,
    PasswordChangeRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    AdminMFAChallengeResponse,
    AdminMFAVerifyRequest,
    AdminMFAVerifyResponse,
    AdminStrongMFAEnrollResponse,
    AdminStrongMFAVerifyRequest,
    AdminStrongMFAVerifyResponse,
    RefreshTokenResponse,
    UserLoginResponse,
    UserRegister,
    UserRegisterResponse,
)
from app.models.user_model import User
from app.models.schemas.user_schemas import UserResponse
from app.repo.audit_repo import AuditRepository
from app.repo.user_repo import UserRepository
from app.security.honeypot_catalog import HONEYPOT_FORM_FIELDS
from app.security.dependencies import bearer_scheme, get_current_user, get_user_role_name
from app.security.jwt_handler import decode_refresh_token
from app.services.auth_service import AuthRateLimitExceeded, AuthService, DuplicateRegistrationAttempt, RefreshDuplicateWithinGrace
from app.services.security_monitoring_service import SecurityMonitoringService


router = APIRouter()
settings = get_settings()


def get_auth_service(session: AsyncSession = Depends(get_db_session)) -> AuthService:
    user_repo = UserRepository(session)
    audit_repo = AuditRepository(session)
    return AuthService(user_repo=user_repo, audit_repo=audit_repo)


def _cookie_secure() -> bool:
    return settings.ENVIRONMENT not in {"development", "local", "test"} and not settings.DEBUG


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    secure = _cookie_secure()
    try:
        refresh_jti = str(decode_refresh_token(refresh_token)["jti"])
    except JWTError as exc:  # defensive: generated token must validate
        raise RuntimeError("generated refresh token failed validation") from exc

    csrf_nonce = secrets.token_urlsafe(32)
    csrf_token = make_csrf_token(refresh_jti, csrf_nonce)
    response.set_cookie(
        access_cookie_name(),
        access_token,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        httponly=True,
        secure=secure,
        samesite="strict",
        path="/",
    )
    response.set_cookie(
        refresh_cookie_name(),
        refresh_token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        httponly=True,
        secure=secure,
        samesite="strict",
        path="/",
    )
    response.set_cookie(
        csrf_cookie_name(),
        csrf_token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        httponly=False,
        secure=secure,
        samesite="strict",
        path="/",
    )


def _set_access_cookie(response: Response, access_token: str) -> None:
    secure = _cookie_secure()
    response.set_cookie(
        access_cookie_name(),
        access_token,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        httponly=True,
        secure=secure,
        samesite="strict",
        path="/",
    )


def _clear_auth_cookies(response: Response) -> None:
    secure = _cookie_secure()
    for name in {
        access_cookie_name(),
        refresh_cookie_name(),
        csrf_cookie_name(),
        HOST_ACCESS_COOKIE,
        HOST_REFRESH_COOKIE,
        HOST_CSRF_COOKIE,
        LEGACY_ACCESS_COOKIE,
        LEGACY_REFRESH_COOKIE,
        LEGACY_CSRF_COOKIE,
    }:
        response.delete_cookie(name, path="/", secure=secure, samesite="strict", httponly=name != csrf_cookie_name() and "csrf" not in name)
    response.delete_cookie(LEGACY_REFRESH_COOKIE, path="/api/v1/auth", secure=secure, samesite="strict", httponly=True)


@router.post(
    "/register",
    response_model=GenericAuthMessage,
    status_code=status.HTTP_202_ACCEPTED,
    responses={400: {"model": HTTPErrorResponse}, 500: {"model": HTTPErrorResponse}},
)
async def register(request: Request, user_data: UserRegister, auth_service: AuthService = Depends(get_auth_service)):
    """Register a new user."""
    extra = getattr(user_data, "model_extra", None) or {}
    touched = sorted(k for k in extra.keys() if str(k) in HONEYPOT_FORM_FIELDS)
    if touched:
        await SecurityMonitoringService(auth_service.user_repo.session).record_signal(
            event_type="bait_registration_field_tampering",
            severity="high",
            client_addr=RateLimitMiddleware._client_ip(request),
            details={"source": "hidden_form_bait", "fields": touched, "path": request.url.path},
            auto_block=True,
        )
        await auth_service.commit_security_side_effects()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Registration could not be completed")
    try:
        await auth_service.register_user(email=str(user_data.email), password=user_data.password, client_addr=RateLimitMiddleware._client_ip(request))
        return GenericAuthMessage(mensagem="If registration can be completed, account instructions were sent")
    except DuplicateRegistrationAttempt:
        await auth_service.commit_security_side_effects()
        return GenericAuthMessage(mensagem="If registration can be completed, account instructions were sent")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Registration could not be completed") from exc


@router.post(
    "/login",
    response_model=UserLoginResponse,
    responses={401: {"model": HTTPErrorResponse}, 400: {"model": HTTPErrorResponse}},
)
async def login(
    request: Request,
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    auth_service: AuthService = Depends(get_auth_service),
):
    """Authenticate user, set HttpOnly cookies and return only safe user/session metadata."""
    try:
        supplied_form = await request.form()
    except Exception:
        supplied_form = {}
    touched_login = sorted(k for k in supplied_form.keys() if str(k) in HONEYPOT_FORM_FIELDS and str(supplied_form.get(k) or "").strip())
    if touched_login:
        await SecurityMonitoringService(auth_service.user_repo.session).record_signal(
            event_type="bait_login_field_tampering",
            severity="high",
            client_addr=RateLimitMiddleware._client_ip(request),
            details={"source": "hidden_form_bait", "fields": touched_login, "path": request.url.path},
            auto_block=True,
        )
        await auth_service.commit_security_side_effects()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Login could not be completed")
    try:
        user = await auth_service.authenticate_user(email=form_data.username, password=form_data.password, client_addr=RateLimitMiddleware._client_ip(request))
    except AuthRateLimitExceeded as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many authentication attempts") from exc
    if not user:
        await auth_service.commit_security_side_effects()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    tokens = await auth_service.create_tokens(user)
    _set_auth_cookies(response, tokens["access_token"], tokens["refresh_token"])
    return UserLoginResponse(
        user_id=str(user.id),
        id=str(user.id),
        email=user.email,
        tipo_plano=user.tipo_plano,
        effective_plan=user.effective_plan,
        plan_status=user.plan_status,
        account_status=user.account_status,
        plan_expires_at=user.plan_expires_at,
        mfa_enabled=bool(user.mfa_enabled),
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/refresh",
    response_model=RefreshTokenResponse,
    responses={401: {"model": HTTPErrorResponse}, 400: {"model": HTTPErrorResponse}},
)
async def refresh_token(
    request: Request,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
):
    """Rotate refresh token from HttpOnly cookie only."""
    refresh_value = get_cookie_strict(request, refresh_cookie_name())
    if not refresh_value:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    try:
        tokens = await auth_service.refresh_token(refresh_value, client_addr=RateLimitMiddleware._client_ip(request))
    except RefreshDuplicateWithinGrace as exc:
        await auth_service.commit_security_side_effects()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Refresh already processed") from exc
    except ValueError as exc:
        _clear_auth_cookies(response)
        await auth_service.commit_security_side_effects()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token") from exc

    _set_auth_cookies(response, tokens["access_token"], tokens["refresh_token"])
    return RefreshTokenResponse(expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60)


@router.post("/logout", response_model=LogoutResponse)
async def logout(
    request: Request,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    """Logout by revoking access and refresh tokens and clearing auth cookies."""
    await auth_service.logout_user(
        refresh_token=get_cookie_any(request, refresh_cookie_name(), LEGACY_REFRESH_COOKIE, HOST_REFRESH_COOKIE),
        access_token=(credentials.credentials if credentials and credentials.scheme.lower() == "bearer" else get_cookie_any(request, access_cookie_name(), LEGACY_ACCESS_COOKIE, HOST_ACCESS_COOKIE)),
        client_addr=RateLimitMiddleware._client_ip(request),
    )
    _clear_auth_cookies(response)
    return LogoutResponse()


@router.post("/verify-email", response_model=GenericAuthMessage, responses={400: {"model": HTTPErrorResponse}})
async def verify_email(request: Request, payload: EmailVerificationConfirm, auth_service: AuthService = Depends(get_auth_service)):
    """Confirm ownership of an email address using a one-time token delivered out of band."""
    ok = await auth_service.verify_email(payload.token, client_addr=RateLimitMiddleware._client_ip(request))
    if not ok:
        await auth_service.commit_security_side_effects()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired verification token")
    return GenericAuthMessage(mensagem="Email verified successfully")


@router.post("/verify-email/resend", response_model=GenericAuthMessage)
async def resend_email_verification(request: Request, payload: EmailVerificationResendRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Request a new email verification message. Response is generic to prevent enumeration."""
    try:
        await auth_service.resend_email_verification(str(payload.email), client_addr=RateLimitMiddleware._client_ip(request))
    except AuthRateLimitExceeded as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many authentication attempts") from exc
    return GenericAuthMessage(mensagem="If verification can be completed, account instructions were sent")


@router.post("/password/reset/request", response_model=GenericAuthMessage)
async def request_password_reset(request: Request, payload: PasswordResetRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Request password reset. Response is intentionally generic to prevent account enumeration."""
    try:
        await auth_service.request_password_reset(str(payload.email), client_addr=RateLimitMiddleware._client_ip(request))
    except AuthRateLimitExceeded as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many authentication attempts") from exc
    return GenericAuthMessage(mensagem="If the account exists, password reset instructions were sent")


@router.post("/password/reset/confirm", response_model=GenericAuthMessage, responses={400: {"model": HTTPErrorResponse}})
async def confirm_password_reset(request: Request, payload: PasswordResetConfirm, auth_service: AuthService = Depends(get_auth_service)):
    """Complete password reset using a one-time token."""
    ok = await auth_service.confirm_password_reset(payload.token, payload.new_password, client_addr=RateLimitMiddleware._client_ip(request))
    if not ok:
        await auth_service.commit_security_side_effects()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token")
    return GenericAuthMessage(mensagem="Password reset completed")


@router.post("/password/change", response_model=GenericAuthMessage, responses={400: {"model": HTTPErrorResponse}, 401: {"model": HTTPErrorResponse}})
async def change_password(
    request: Request,
    response: Response,
    payload: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
):
    """Change current user's password and clear existing cookies after session_version bump."""
    ok = await auth_service.change_password(current_user, payload.current_password, payload.new_password, client_addr=RateLimitMiddleware._client_ip(request))
    if not ok:
        await auth_service.commit_security_side_effects()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password change could not be completed")
    _clear_auth_cookies(response)
    return GenericAuthMessage(mensagem="Password changed successfully; sign in again")




@router.post("/admin/strong-mfa/enroll", response_model=AdminStrongMFAEnrollResponse, responses={403: {"model": HTTPErrorResponse}})
async def enroll_admin_strong_mfa(
    request: Request,
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
):
    """Begin TOTP enrollment for strong super_admin MFA."""
    if get_user_role_name(current_user) != "super_admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Strong admin MFA is only available to super_admin users")
    try:
        secret, otpauth_url = await auth_service.begin_strong_admin_mfa_enrollment(current_user, client_addr=RateLimitMiddleware._client_ip(request))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Strong admin MFA enrollment unavailable") from exc
    return AdminStrongMFAEnrollResponse(secret=secret, otpauth_url=otpauth_url)


@router.post("/admin/strong-mfa/verify", response_model=AdminStrongMFAVerifyResponse, responses={400: {"model": HTTPErrorResponse}, 403: {"model": HTTPErrorResponse}})
async def verify_admin_strong_mfa(
    request: Request,
    response: Response,
    payload: AdminStrongMFAVerifyRequest,
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
):
    """Verify TOTP for strong super_admin MFA and bind it to the current session."""
    if get_user_role_name(current_user) != "super_admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Strong admin MFA is only available to super_admin users")
    ok = await auth_service.verify_strong_admin_mfa(current_user, payload.code, client_addr=RateLimitMiddleware._client_ip(request))
    if not ok:
        await auth_service.commit_security_side_effects()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid strong MFA code")
    access_token = await auth_service.create_strong_mfa_access_token(current_user)
    _set_access_cookie(response, access_token)
    return AdminStrongMFAVerifyResponse()


@router.post("/admin/mfa/challenge", response_model=AdminMFAChallengeResponse, responses={403: {"model": HTTPErrorResponse}})
async def request_admin_mfa_challenge(
    request: Request,
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
):
    """Send an out-of-band administrative step-up code for super_admin."""
    if get_user_role_name(current_user) != "super_admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin step-up is only available to super_admin users")
    try:
        await auth_service.request_admin_mfa_challenge(current_user, client_addr=RateLimitMiddleware._client_ip(request))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin step-up challenge unavailable") from exc
    return AdminMFAChallengeResponse()


@router.post("/admin/mfa/verify", response_model=AdminMFAVerifyResponse, responses={400: {"model": HTTPErrorResponse}, 403: {"model": HTTPErrorResponse}})
async def verify_admin_mfa_challenge(
    request: Request,
    response: Response,
    payload: AdminMFAVerifyRequest,
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
):
    """Verify an out-of-band administrative step-up code for super_admin."""
    if get_user_role_name(current_user) != "super_admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin step-up is only available to super_admin users")
    ok = await auth_service.verify_admin_mfa_challenge(current_user, payload.code, client_addr=RateLimitMiddleware._client_ip(request))
    if not ok:
        await auth_service.commit_security_side_effects()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired admin step-up code")
    access_token = await auth_service.create_step_up_access_token(current_user)
    _set_access_cookie(response, access_token)
    return AdminMFAVerifyResponse()


@router.get("/me", response_model=UserResponse, responses={401: {"model": HTTPErrorResponse}})
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current authenticated user's effective account and plan state."""
    return current_user
