"""
Web routes for serving frontend pages.
"""
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse,RedirectResponse
from fastapi.templating import Jinja2Templates

from app.security.dependencies import get_current_user_or_redirect

router = APIRouter()
templates = Jinja2Templates(directory="web/templates")


def get_templates():
    """Dependency to get templates instance."""
    return templates


@router.get("/", response_class=HTMLResponse)
async def index_page(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve the home page."""
    return templates.TemplateResponse(
        "pages/index.html",
        {"request": request, "api_base_url": request.url.scheme + "://" + request.url.netloc}
    )


@router.get("/login", response_class=HTMLResponse)
async def login_page(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve the login page."""
    return templates.TemplateResponse(
        "pages/login.html",
        {"request": request, "api_base_url": request.url.scheme + "://" + request.url.netloc}
    )


@router.get("/cadastro", response_class=HTMLResponse)
async def register_page(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve the registration page."""
    return templates.TemplateResponse(
        "pages/cadastro.html",
        {"request": request, "api_base_url": request.url.scheme + "://" + request.url.netloc}
    )


@router.get("/catalogo", response_class=HTMLResponse)
async def catalog_page(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve the catalog page."""
    return templates.TemplateResponse(
        "pages/catalogo.html",
        {"request": request, "api_base_url": request.url.scheme + "://" + request.url.netloc}
    )


@router.get("/anime", response_class=HTMLResponse)
async def anime_detail_page(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve the anime detail page."""
    return templates.TemplateResponse(
        "pages/anime_detail.html",
        {"request": request, "api_base_url": request.url.scheme + "://" + request.url.netloc}
    )


@router.get("/player", response_class=HTMLResponse)
async def player_page(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve the player page."""
    return templates.TemplateResponse(
        "pages/player.html",
        {"request": request, "api_base_url": request.url.scheme + "://" + request.url.netloc}
    )


# Protected pages (require authentication)
@router.get("/perfil", response_class=HTMLResponse)
async def profile_page(
    request: Request,
    current_user: dict = Depends(get_current_user_or_redirect),
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve the profile page (requires authentication)."""
    return templates.TemplateResponse(
        "pages/perfil.html",
        {"request": request, "user": current_user, "api_base_url": request.url.scheme + "://" + request.url.netloc}
    )


@router.get("/minha-lista", response_class=HTMLResponse)
async def my_list_page(
    request: Request,
    current_user: dict = Depends(get_current_user_or_redirect),
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve the my list page (requires authentication)."""
    return templates.TemplateResponse(
        "pages/minha_lista.html",
        {"request": request, "user": current_user, "api_base_url": request.url.scheme + "://" + request.url.netloc}
    )


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(
    request: Request,
    current_user: dict = Depends(get_current_user_or_redirect),
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve the dashboard page (requires authentication)."""
    return templates.TemplateResponse(
        "pages/dashboard.html",
        {"request": request, "user": current_user, "api_base_url": request.url.scheme + "://" + request.url.netloc}
    )


# Honeypot routes (for security)
@router.get("/hidden/special-episode", response_class=HTMLResponse)
async def honeypot_special_episode(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve a honeypot page for detecting attackers."""
    # Log the honeypot hit (in a real implementation, this would go to audit service)
    # For now, we'll just return the template
    return templates.TemplateResponse(
        "pages/honeypots/hidden_special_episode.html",
        {"request": request}
    )


@router.get("/admin-panel/login", response_class=HTMLResponse)
async def honeypot_admin_login(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve a honeypot admin login page."""
    return templates.TemplateResponse(
        "pages/honeypots/admin_panel_login.html",
        {"request": request}
    )


@router.get("/backup/.env.bak", response_class=HTMLResponse)
async def honeypot_env_backup(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates)
):
    logger.warning(
        "HONEYPOT HIT | IP=%s | PATH=%s | UA=%s",
        request.client.host,
        request.url.path,
        request.headers.get("user-agent", "Unknown")
    )

    return templates.TemplateResponse(
        "pages/honeypots/backup_env_bak.html",
        {
            "request": request,
            "now": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    )
    
#@router.get("/backup/.env.bak")
#async def honeypot_env_backup():
#    return RedirectResponse(
#        url="https://www.youtube.com/watch?v=d_mR2LeOkBQ",
#        status_code=302
#    )


@router.get("/api/v1/internal", response_class=HTMLResponse)
async def honeypot_internal_api(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve a honeypot fake internal API docs."""
    return templates.TemplateResponse(
        "pages/honeypots/api_v1_internal.html",
        {"request": request}
    )


@router.get("/debug/console", response_class=HTMLResponse)
async def honeypot_debug_console(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve a honeypot fake debug console."""
    return templates.TemplateResponse(
        "pages/honeypots/debug_console.html",
        {"request": request}
    )


@router.get("/api/users/1/profile", response_class=HTMLResponse)
async def honeypot_user_profile(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve a honeypot fake user profile endpoint (IDOR test)."""
    return templates.TemplateResponse(
        "pages/honeypots/api_users_1_profile.html",
        {"request": request}
    )
