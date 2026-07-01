"""
Web routes for serving frontend pages.
"""
from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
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
@router.get("/anime/{anime_id}", response_class=HTMLResponse)
async def anime_detail_page(
    request: Request,
    anime_id: str | None = None,
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve the anime detail page."""
    return templates.TemplateResponse(
        "pages/anime_detail.html",
        {"request": request, "anime_id": anime_id, "api_base_url": request.url.scheme + "://" + request.url.netloc}
    )


@router.get("/player", response_class=HTMLResponse)
async def player_page(
    request: Request,
    current_user: dict = Depends(get_current_user_or_redirect),
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve the player page."""
    return templates.TemplateResponse(
        "pages/player.html",
        {"request": request, "api_base_url": request.url.scheme + "://" + request.url.netloc}
    )




@router.get("/verify-email", response_class=HTMLResponse)
async def verify_email_page(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve the email verification landing page. Tokens are carried in URL fragments."""
    return templates.TemplateResponse(
        "pages/verify_email.html",
        {"request": request, "api_base_url": request.url.scheme + "://" + request.url.netloc}
    )


@router.get("/password-reset", response_class=HTMLResponse)
async def password_reset_page(
    request: Request,
    templates: Jinja2Templates = Depends(get_templates)
):
    """Serve the password reset landing page. Tokens are carried in URL fragments."""
    return templates.TemplateResponse(
        "pages/password_reset.html",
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
