"""
Authentication routes.
Handles user registration, login, token refresh, and logout.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db_session
from app.repo.user_repo import UserRepository
from app.models.user_model import User
from app.models.schemas.auth_schemas import UserRegister, UserLogin, Token, TokenRefresh, UserResponse, ForgotPassword, ResetPassword
from app.security.password_handler import get_password_hash, verify_password
from app.security.jwt_handler import create_access_token, create_refresh_token, decode_token
from app.security.token_blacklist import blacklist_token, is_token_blacklisted
from app.security.dependencies import get_current_user
from app.utils.response_wrapper import create_response
from app.config.config import settings

router = APIRouter()

@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserRegister,
    session: AsyncSession = Depends(get_db_session)
):
    """
    Register a new user.
    Defaults to free plan and free_user role.
    """
    user_repo = UserRepository(session)

    # Check if user already exists (by email hash)
    # In a real app, we'd hash the email and check against email_hash
    # For simplicity, we're skipping this check here but it should be implemented
    existing_user = await user_repo.get_by_email_hash(user_data.email)  # This would need email hashing
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists"
        )

    # Create new user
    # Note: In reality, we would:
    # 1. Hash the email for storage (email_hash)
    # 2. Hash the password
    # 3. Get the default role (free_user)
    # 4. Set tipo_plano to "free"
    # For this example, we'll simulate the process

    # This is a simplified implementation - in reality you'd need to:
    # - Hash the email before storing/checking
    # - Get the role_id for "free_user" role
    # For now, we'll create a mock user

    new_user = User(
        email_hash="hashed_email_placeholder",  # Would be actual email hash
        senha_hash=get_password_hash(user_data.password),
        role_id="role_id_placeholder",  # Would be actual role ID for free_user
        tipo_plano="free"
    )

    created_user = await user_repo.create({
        "email_hash": new_user.email_hash,
        "senha_hash": new_user.senha_hash,
        "role_id": new_user.role_id,
        "tipo_plano": new_user.tipo_plano
    })

    # Return user info (without sensitive data)
    user_response = UserResponse(
        id=str(created_user.id),
        email="user@example.com",  # Would be actual email in real implementation
        tipo_plano=created_user.tipo_plano,
        role="free_user",  # Would be actual role name
        criado_em=created_user.criado_em
    )

    return create_response(
        success=True,
        message="User registered successfully",
        data=user_response.dict()
    )

@router.post("/login")
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: AsyncSession = Depends(get_db_session)
):
    """
    Login user and return access + refresh tokens.
    """
    user_repo = UserRepository(session)

    # Find user by email (hashed)
    # This is simplified - in reality you'd hash the email and search by email_hash
    user = await user_repo.get_by_email_hash("hashed_email_placeholder")  # Would be actual email hash

    if not user or not verify_password(form_data.password, user.senha_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check if user is active (would check is_active field if we had one)

    # Create tokens
    access_token = create_access_token(data={"sub": str(user.id)})
    refresh_token = create_refresh_token(data={"sub": str(user.id)})

    return create_response(
        success=True,
        message="Login successful",
        data={
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer"
        }
    )

@router.post("/refresh")
async def refresh_token(
    token_data: TokenRefresh,
    session: AsyncSession = Depends(get_db_session)
):
    """
    Refresh access token using refresh token.
    Implements refresh token rotation.
    """
    # Check if refresh token is blacklisted
    if is_token_blacklisted(token_data.refresh_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Decode refresh token
    payload = decode_token(token_data.refresh_token)
    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Get user from database
    user_repo = UserRepository(session)
    user = await user_repo.get_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Blacklist the old refresh token (implementing rotation)
    blacklist_token(token_data.refresh_token)

    # Create new tokens
    new_access_token = create_access_token(data={"sub": str(user.id)})
    new_refresh_token = create_refresh_token(data={"sub": str(user.id)})

    return create_response(
        success=True,
        message="Token refreshed successfully",
        data={
            "access_token": new_access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer"
        }
    )

@router.post("/logout")
async def logout(
    token: str = Depends(oauth2_scheme),
    session: AsyncSession = Depends(get_db_session)
):
    """
    Logout user by blacklisting refresh token.
    Note: In a complete implementation, we would need to get the refresh token
    from somewhere (possibly request body or another cookie).
    For this example, we're blacklisting the access token as well.
    """
    # Blacklist the access token
    blacklist_token(token)

    # In a complete implementation, we would also blacklist the refresh token
    # which would need to be extracted from the request (e.g., from a cookie)

    return create_response(
        success=True,
        message="Logged out successfully"
    )

# Password reset endpoints would go here
@router.post("/forgot-password")
async def forgot_password(
    forgot_data: ForgotPassword,
    session: AsyncSession = Depends(get_db_session)
):
    """
    Initiate password reset process.
    In a real implementation, this would send an email with a reset token.
    """
    # This is a placeholder - in reality you would:
    # 1. Check if user exists
    # 2. Generate a reset token
    # 3. Store the token with expiration
    # 4. Send email with reset link

    # For security, we always return the same message regardless of whether email exists
    return create_response(
        success=True,
        message="If the email exists in our system, you will receive a password reset link"
    )

@router.post("/reset-password")
async def reset_password(
    reset_data: ResetPassword,
    session: AsyncSession = Depends(get_db_session)
):
    """
    Reset password using reset token.
    """
    # This is a placeholder - in reality you would:
    # 1. Validate the reset token
    # 2. Find the associated user
    # 3. Update the password hash
    # 4. Invalidate the reset token

    return create_response(
        success=True,
        message="Password has been reset successfully"
    )