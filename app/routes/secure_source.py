"""Audited short-lived access to clean frontend source assets.

Production browser traffic receives obfuscated/minified assets from Nginx. This
route is for trusted operators who generate an expiring signed token locally and
need to inspect the clean source. Invalid attempts are logged to SIEM and can be
auto-blocked.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, Query, Request
from starlette.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.config import get_settings
from app.db.session import get_db_session
from app.middleware.rate_limit_middleware import RateLimitMiddleware
from app.services.secure_source_access_service import SecureSourceAccessService, SourceAccessTokenError
from app.services.security_monitoring_service import SecurityMonitoringService

router = APIRouter()


@router.get("/source/{asset_path:path}")
async def get_clean_source_asset(asset_path: str, request: Request, q: str | None = Query(default=None, max_length=4096), session: AsyncSession = Depends(get_db_session)):
    settings = get_settings()
    client_ip = RateLimitMiddleware._client_ip(request)
    monitor = SecurityMonitoringService(session)
    access = SecureSourceAccessService()
    if not settings.SOURCE_ACCESS_ENABLED:
        await monitor.record_signal(
            event_type="secure_key_access_disabled",
            severity="medium",
            client_addr=client_ip,
            details={"asset_path": asset_path, "user_agent": request.headers.get("user-agent")},
            auto_block=False,
        )
        return Response(access.decoy_payload(asset_path), media_type="text/plain; charset=utf-8", status_code=404)
    try:
        claims = access.verify(q)
        path = access.resolve_allowed_file(asset_path)
    except SourceAccessTokenError as exc:
        await monitor.record_signal(
            event_type="secure_key_access",
            severity="high",
            client_addr=client_ip,
            details={"status": "failed", "reason": str(exc), "asset_path": asset_path, "user_agent": request.headers.get("user-agent")},
            auto_block=settings.SOURCE_ACCESS_AUTO_BLOCK_FAILURES,
            block_ttl_seconds=settings.HONEYPOT_AUTO_BLOCK_TTL_SECONDS,
        )
        return Response(access.decoy_payload(asset_path), media_type=access.content_type_for(Path(asset_path)), status_code=200, headers={"Cache-Control": "no-store", "X-Security-Decoy": "true"})
    except FileNotFoundError as exc:
        await monitor.record_signal(
            event_type="secure_source_path_probe",
            severity="high",
            client_addr=client_ip,
            details={"status": "failed", "reason": str(exc), "asset_path": asset_path, "user_agent": request.headers.get("user-agent")},
            auto_block=settings.SOURCE_ACCESS_AUTO_BLOCK_FAILURES,
            block_ttl_seconds=settings.HONEYPOT_AUTO_BLOCK_TTL_SECONDS,
        )
        return Response(access.decoy_payload(asset_path), media_type="text/plain; charset=utf-8", status_code=200, headers={"Cache-Control": "no-store", "X-Security-Decoy": "true"})

    await monitor.record_signal(
        event_type="secure_key_access",
        severity="low",
        client_addr=client_ip,
        details={"status": "success", "asset_path": asset_path, "subject": claims.subject, "nonce_prefix": claims.nonce[:8], "user_agent": request.headers.get("user-agent")},
        auto_block=False,
    )
    data = path.read_bytes()
    return Response(data, media_type=access.content_type_for(path), headers={"Cache-Control": "no-store", "X-Source-Access": "granted"})
