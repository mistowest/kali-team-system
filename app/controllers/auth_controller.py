"""
Auth controller handling authentication-related HTTP endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.config.config import get_settings
from app.services.auth_service import AuthService
from app.repo.user_repo import UserRepository
from app.repo.audit_repo import AuditRepository
from app.models.schemas.auth_schemas import (
    UserRegister,
    UserRegisterResponse,
    UserLogin,
    UserLoginResponse,
    TokenResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    LogoutResponse,
    HTTPErrorResponse
)
from app.security.dependencies import get_current_user
from app.models.user_model import User


router = APIRouter()
settings = get_settings()


def get_auth_service(
    session: AsyncSession = Depends(get_db_session)
) -> AuthService:
    """
    Dependency to get auth service instance.

    Args:
        session: Database session

    Returns:
        AuthService: Auth service instance
    """
    user_repo = UserRepository(session)
    audit_repo = AuditRepository(session)
    return AuthService(user_repo=user_repo, audit_repo=audit_repo)


@router.post(
    "/register",
    response_model=UserRegisterResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def register(
    user_data: UserRegister,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Register a new user.

    Args:
        user_data: User registration data

    Returns:
        UserRegisterResponse: Created user data
    """
    try:
        user = await auth_service.register_user(
            email=user_data.email,
            password=user_data.password
        )
        return UserRegisterResponse(
            id=str(user.id),
            email=user.email,  # In real implementation, this would not be the actual email
            tipo_plano=user.tipo_plano,
            criado_em=user.criado_em
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post(
    "/login",
    response_model=UserLoginResponse,
    responses={
        401: {"model": HTTPErrorResponse},
        400: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Authenticate user and return access and refresh tokens.

    Args:
        form_data: OAuth2 password form with username (email) and password

    Returns:
        UserLoginResponse: Access token, refresh token, and user data
    """
    user = await auth_service.authenticate_user(
        email=form_data.username,
        password=form_data.password
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    tokens = await auth_service.create_tokens(user)
    return UserLoginResponse(
        access_token=tokens["access_token"],
        refresh_token=tokens["refresh_token"],
        token_type="bearer",
        user_id=str(user.id),
        email=user.email,  # In real implementation, this would not be the actual email
        tipo_plano=user.tipo_plano,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60  # Convert to seconds
    )


@router.post(
    "/refresh",
    response_model=RefreshTokenResponse,
    responses={
        401: {"model": HTTPErrorResponse},
        400: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def refresh_token(
    token_data: RefreshTokenRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Refresh access token using refresh token.

    Args:
        token_data: Refresh token request

    Returns:
        RefreshTokenResponse: New access and refresh tokens
    """
    try:
        tokens = await auth_service.refresh_token(token_data.refresh_token)
        return RefreshTokenResponse(
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"],
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60  # Convert to seconds
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post(
    "/logout",
    response_model=LogoutResponse,
    responses={
        500: {"model": HTTPErrorResponse}
    }
)
async def logout(
    token_data: RefreshTokenRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Logout user by blacklisting refresh token.

    Args:
        token_data: Refresh token to blacklist

    Returns:
        LogoutResponse: Confirmation message
    """
    try:
        await auth_service.logout_user(token_data.refresh_token)
        return LogoutResponse()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get(
    "/me",
    response_model=UserRegisterResponse,
    responses={
        401: {"model": HTTPErrorResponse},
        500: {"model": HTTPErrorResponse}
    }
)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current user's information.

    Args:
        current_user: Current authenticated user

    Returns:
        UserRegisterResponse: Current user data
    """
    return UserRegisterResponse(
        id=str(current_user.id),
        email=current_user.email,  # In real implementation, this would not be the actual email
        tipo_plano=current_user.tipo_plano,
        criado_em=current_user.criado_em
    )