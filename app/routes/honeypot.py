"""Contextual low-interaction honeypots and bait endpoints for CalangoTube.

These traps are intentionally application-shaped. They do not expose high-
interaction systems, real data, shells, real admin panels or production secrets.
They emit SIEM-ready events and optionally trigger application-level IP blocks.
"""
from __future__ import annotations

import html
from typing import Any

from fastapi import APIRouter, Depends, Request
from starlette.responses import HTMLResponse, JSONResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.config import get_settings
from app.db.session import get_db_session
from app.middleware.rate_limit_middleware import RateLimitMiddleware
from app.security.honeypot_catalog import CONTEXTUAL_API_HONEYPOT_PATHS, CONTEXTUAL_WEB_HONEYPOT_PATHS
from app.services.security_monitoring_service import SecurityMonitoringService

router = APIRouter()

FAKE_ADMIN_USER = "admin"
FAKE_ADMIN_PASSWORD = "admin"
YOUTUBE_BAIT_ID = "VpTf92OhfRQ"


def _client_ip(request: Request) -> str:
    return RateLimitMiddleware._client_ip(request)


async def _trip(
    request: Request,
    session: AsyncSession,
    event_type: str,
    bait_kind: str,
    *,
    severity: str | None = None,
    extra: dict[str, Any] | None = None,
    block: bool = True,
) -> None:
    settings = get_settings()
    ip = _client_ip(request)
    details = {
        "path": request.url.path,
        "method": request.method,
        "bait_kind": bait_kind,
        "query_keys": sorted(request.query_params.keys()),
        "user_agent": request.headers.get("user-agent"),
        "referer": request.headers.get("referer"),
        "accept": request.headers.get("accept"),
    }
    if extra:
        details.update(extra)
    await SecurityMonitoringService(session).record_signal(
        event_type=event_type,
        severity=severity or ("critical" if event_type.startswith("honeypot") or event_type.startswith("bait") else "high"),
        client_addr=ip,
        details=details,
        auto_block=bool(block and settings.HONEYPOT_ENABLED),
        block_ttl_seconds=settings.HONEYPOT_AUTO_BLOCK_TTL_SECONDS,
        permanent_block=settings.HONEYPOT_PERMANENT_BLOCK,
    )


def _guard_script() -> str:
    # The guard itself is also shipped as an obfuscated static asset. This inline
    # bootstrap helps if a scanner blocks static assets while still loading HTML.
    return """<script>try{document.addEventListener('contextmenu',function(e){e.preventDefault();navigator.sendBeacon&&navigator.sendBeacon('/api/v1/security/bait/client-tamper?r=contextmenu','1')},{capture:true});document.addEventListener('keydown',function(e){var k=String(e.key||'').toUpperCase();if(k==='F12'||(e.ctrlKey&&e.shiftKey&&['I','J','C'].indexOf(k)>-1)||(e.ctrlKey&&['U','S'].indexOf(k)>-1)){e.preventDefault();e.stopPropagation();navigator.sendBeacon&&navigator.sendBeacon('/api/v1/security/bait/client-tamper?r=key_'+encodeURIComponent(k),'1')}},{capture:true})}catch(e){}</script>"""


def _fake_admin_login_page(message: str | None = None, *, flavor: str = "admin") -> str:
    title = {
        "admin": "Admin Console",
        "cms": "CalangoTube Studio CMS",
        "moderation": "Moderation Queue",
        "billing": "Billing Operations",
        "observability": "Operations Console",
    }.get(flavor, "Admin Console")
    subtitle = {
        "admin": "Restricted maintenance area. Use your local emergency credentials.",
        "cms": "Internal content publishing console.",
        "moderation": "Reviewer-only moderation queue.",
        "billing": "Subscription override and chargeback console.",
        "observability": "Internal telemetry and export console.",
    }.get(flavor, "Restricted maintenance area.")
    msg = f'<p class="error">{html.escape(message)}</p>' if message else ""
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(title)}</title><link rel="stylesheet" href="/static/css/tokens.css"><style>body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#090b12;color:#e7edf7;font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;user-select:none}}.box{{width:min(440px,92vw);padding:32px;border:1px solid rgba(255,255,255,.14);border-radius:18px;background:linear-gradient(180deg,rgba(255,255,255,.08),rgba(255,255,255,.03));box-shadow:0 30px 90px rgba(0,0,0,.42)}}h1{{margin:0 0 8px;font-size:1.5rem}}p{{color:#aeb8cc}}label{{display:block;margin:16px 0 6px;color:#cfd7e6}}input{{box-sizing:border-box;width:100%;padding:12px;border-radius:10px;border:1px solid rgba(255,255,255,.18);background:#0f1320;color:#fff}}button{{width:100%;margin-top:20px;padding:12px;border:0;border-radius:10px;background:#ef4444;color:#fff;font-weight:700;cursor:pointer}}.error{{color:#fca5a5}}</style></head><body data-honeypot="fake-admin-login" data-bait-flavor="{html.escape(flavor)}"><main class="box"><h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p>{msg}<form method="post" action="/admin" autocomplete="off"><label for="username">Usuário</label><input id="username" name="username" value="" autofocus><label for="password">Senha</label><input id="password" name="password" type="password" value=""><input type="text" name="website_url" tabindex="-1" autocomplete="off" style="position:absolute;left:-9999px;width:1px;height:1px;opacity:0"><button type="submit">Entrar</button></form></main><script src="/static/js/honeypot-guard.js" defer></script>{_guard_script()}</body></html>'''


def _fake_admin_taunt_page() -> str:
    src = f"https://www.youtube.com/embed/{YOUTUBE_BAIT_ID}?autoplay=1&mute=0&loop=1&playlist={YOUTUBE_BAIT_ID}&controls=0&rel=0&modestbranding=1&playsinline=1"
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Admin Console</title><style>html,body{{margin:0;min-height:100%;background:#050505;color:#fff;font-family:Impact,Haettenschweiler,"Arial Narrow Bold",sans-serif;overflow:hidden;user-select:none}}.wrap{{min-height:100vh;display:grid;place-items:center;text-align:center;padding:24px;background:radial-gradient(circle at top,#7f1d1d 0,#111 50%,#000 100%)}}h1{{font-size:clamp(2rem,7vw,6rem);line-height:1.02;margin:0 0 24px;text-transform:uppercase;text-shadow:0 6px 28px rgba(239,68,68,.7)}}.frame{{border:4px solid #ef4444;border-radius:16px;padding:10px;background:#000;box-shadow:0 0 70px rgba(239,68,68,.65)}}iframe{{max-width:90vw;max-height:51vw;border-radius:10px}}.noise{{position:fixed;inset:0;pointer-events:none;background:repeating-linear-gradient(0deg,rgba(255,255,255,.04),rgba(255,255,255,.04) 1px,transparent 1px,transparent 3px);mix-blend-mode:screen}}</style></head><body data-honeypot="fake-admin-success"><main class="wrap"><section><h1>ONI! VOCÊ NÃO É TUDO ISSO, NÃO SE ACHE O PICA PORQUE VOCÊ NÃO É... BEIJO DO SARGENTÃO</h1><div class="frame"><iframe id="bait-video" width="560" height="315" src="{html.escape(src, quote=True)}" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div></section></main><div class="noise"></div><script src="/static/js/honeypot-guard.js" defer></script>{_guard_script()}</body></html>'''


def _fake_forbidden_page(*, label: str = "request rejected") -> str:
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>403</title><style>body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#0b1020;color:#e5e7eb;font-family:system-ui,sans-serif;user-select:none}}.card{{max-width:540px;padding:28px;border-radius:16px;border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.04)}}code{{color:#fca5a5}}</style></head><body data-honeypot="forbidden-route"><main class="card"><h1>403 Forbidden</h1><p>Invalid secret key.</p><p><code>{html.escape(label)}</code></p></main><script src="/static/js/honeypot-guard.js" defer></script>{_guard_script()}</body></html>'''


def _honeypot_csp(response: Response) -> Response:
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    response.headers["X-Honeypot-Decoy"] = "1"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: blob:; frame-src https://www.youtube.com https://www.youtube-nocookie.com; "
        "connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self';"
    )
    return response


async def contextual_low_interaction_honeypot(request: Request, session: AsyncSession = Depends(get_db_session)):
    path = request.url.path
    api = path.startswith("/api/")
    event = "honeypot_contextual_api_route" if api else "honeypot_contextual_web_route"
    await _trip(request, session, event, "contextual_streaming_low_interaction_route", extra={"matched_path": path})
    if request.method.upper() == "GET" and not api:
        flavor = "cms" if any(x in path for x in ("cms", "studio", "content")) else "observability"
        if any(x in path for x in ("cms", "studio", "moderation", "billing")):
            return _honeypot_csp(HTMLResponse(_fake_admin_login_page(flavor=flavor), status_code=200))
        return _honeypot_csp(HTMLResponse(_fake_forbidden_page(label="internal console unavailable"), status_code=403))
    return JSONResponse(status_code=403, content={"detail": "Invalid secret key"}, headers={"X-Honeypot-Decoy": "1"})


@router.get("/admin")
@router.get("/admin/login")
@router.get("/admin/{rest:path}")
@router.get("/administrator")
@router.get("/adm")
@router.get("/painel-admin")
@router.get("/painel-administrativo")
async def fake_admin_panel(request: Request, session: AsyncSession = Depends(get_db_session), rest: str | None = None):
    await _trip(request, session, "honeypot_fake_admin_panel_view", "fake_admin_panel", severity="high", block=False)
    return _honeypot_csp(HTMLResponse(_fake_admin_login_page()))


@router.post("/admin")
@router.post("/admin/login")
@router.post("/admin/{rest:path}")
@router.post("/administrator")
@router.post("/adm")
@router.post("/painel-admin")
@router.post("/painel-administrativo")
async def fake_admin_login(request: Request, session: AsyncSession = Depends(get_db_session), rest: str | None = None):
    content_type = request.headers.get("content-type", "").split(";", 1)[0].lower()
    username = ""
    password = ""
    bait_fields: list[str] = []
    if content_type == "application/json":
        try:
            body = await request.json()
        except Exception:
            body = {}
        if isinstance(body, dict):
            username = str(body.get("username") or body.get("user") or "")
            password = str(body.get("password") or body.get("senha") or "")
            bait_fields = [str(k) for k, v in body.items() if str(k) in {"website_url", "role_id", "tipo_plano", "client_price", "bait_item"} and v]
    else:
        try:
            form = await request.form()
        except Exception:
            form = {}
        username = str(form.get("username") or form.get("user") or "")
        password = str(form.get("password") or form.get("senha") or "")
        bait_fields = [str(k) for k in ("website_url", "role_id", "tipo_plano", "client_price", "bait_item") if form.get(k)]

    correct = username == FAKE_ADMIN_USER and password == FAKE_ADMIN_PASSWORD
    event = "honeypot_fake_admin_login_success" if correct else "honeypot_fake_admin_login_failed"
    if bait_fields:
        event = "honeypot_fake_admin_overpost_tamper"
    await _trip(
        request,
        session,
        event,
        "fake_admin_panel_credentials",
        severity="critical" if correct or bait_fields else "high",
        extra={"username": username[:64], "credential_pair": "admin:admin" if correct else "non_bait_value", "bait_fields": bait_fields},
        block=True,
    )
    if correct:
        return _honeypot_csp(HTMLResponse(_fake_admin_taunt_page()))
    return _honeypot_csp(HTMLResponse(_fake_admin_login_page("Credenciais inválidas."), status_code=403))


@router.post("/api/v1/security/bait/price-check")
async def bait_price_check(request: Request, session: AsyncSession = Depends(get_db_session)):
    try:
        body = await request.json()
    except Exception:
        body = {}
    await _trip(request, session, "bait_price_manipulation", "client_side_price", extra={"submitted_keys": sorted(body.keys()) if isinstance(body, dict) else []})
    return JSONResponse(status_code=403, content={"detail": "Invalid price signature"})


@router.api_route("/api/v1/security/bait/items/claim", methods=["GET", "POST"])
@router.api_route("/api/v1/security/bait/items/{item_id}/claim", methods=["GET", "POST"])
async def bait_item_claim(request: Request, item_id: str | None = None, session: AsyncSession = Depends(get_db_session)):
    await _trip(request, session, "bait_item_claim_attempt", "club_penguin_style_bait_item", extra={"item_id": (item_id or request.query_params.get("item") or "unknown")[:120]})
    return JSONResponse(status_code=403, content={"detail": "Item unavailable"})


@router.api_route("/api/v1/security/bait/client-tamper", methods=["GET", "POST"])
async def bait_client_tamper(request: Request, session: AsyncSession = Depends(get_db_session)):
    reason = request.query_params.get("r") or "client_tamper_signal"
    await _trip(request, session, "honeypot_client_tamper_signal", "anti_inspection_guard", severity="high", extra={"reason": reason})
    return Response(status_code=204)


# Register generic contextual honeypots after the explicit fake admin routes so
# /admin keeps the credential bait behavior.
for _api_path in CONTEXTUAL_API_HONEYPOT_PATHS:
    router.add_api_route(_api_path, contextual_low_interaction_honeypot, methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)

for _web_path in CONTEXTUAL_WEB_HONEYPOT_PATHS:
    if _web_path in {"admin", "administrator", "adm", "painel-admin", "painel-administrativo"}:
        continue
    router.add_api_route(f"/{_web_path}", contextual_low_interaction_honeypot, methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
    router.add_api_route(f"/{_web_path}/{{rest:path}}", contextual_low_interaction_honeypot, methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
