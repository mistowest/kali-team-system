"""
Authentication service handling user registration, login, and token management.
"""
from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID

import jwt
from passlib.context import CryptContext

from app.config.config import get_settings
from app.repo.user_repo import UserRepository
from app.models.user_model import User
from app.models.role_model import Role
from app.repo.audit_repo import AuditRepository
from app.models.audit_model import UserChangesLog, SecurityEventLog
from app.security.password_handler import verify_password, get_password_hash
from app.security.token_blacklist import is_token_blacklisted, add_token_to_blacklist
from app.security.jwt_handler import create_access_token, create_refresh_token, decode_token


settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    """
    Service for authentication-related operations.

    Handles:
    - User registration
    - User login/logout
    - Token creation and validation
    - Password hashing and verification
    - Refresh token rotation
    - Audit logging for auth events
    """

    def __init__(
        self,
        user_repo: UserRepository,
        audit_repo: AuditRepository
    ):
        """
        Initialize auth service.

        Args:
            user_repo: User repository instance
            audit_repo: Audit repository instance
        """
        self.user_repo = user_repo
        self.audit_repo = audit_repo

    async def register_user(
        self,
        email: str,
        password: str,
        role_id: Optional[UUID] = None
    ) -> User:
        """
        Register a new user.

        Args:
            email: User's email address
            password: User's plain text password
            role_id: Role ID (defaults to free_user role if not provided)

        Returns:
            User: Created user object

        Raises:
            ValueError: If email already exists
        """
        from app.repo.role_repo import RoleRepository
        from app.db.session import AsyncSessionLocal

        # Check if user already exists
        async with AsyncSessionLocal() as session:
            user_repo = UserRepository(session)
            existing_user = await user_repo.get_by_email_hash(
                # In real implementation, we would hash the email for lookup
                # For now, we'll use a simple approach
                email  # This is simplified - real implementation should use email hashing
            )
            if existing_user:
                # Log security event for duplicate registration attempt
                audit_repo = AuditRepository(session)
                await audit_repo.log_security_event(
                    event_type="duplicate_registration_attempt",
                    severity="medium",
                    client_addr="unknown",  # Would be obtained from request in real implementation
                    details={"email": email}
                )
                raise ValueError("User with this email already exists")

            # Get default role (free_user) if not specified
            if role_id is None:
                role_repo = RoleRepository(session)
                free_user_role = await role_repo.get_by_name("free_user")
                if free_user_role:
                    role_id = free_user_role.id
                else:
                    # Fallback to creating a basic role if free_user doesn't exist
                    role_id = UUID("00000000-0000-0000-0000-000000000001")

            # Hash password
            hashed_password = get_password_hash(password)

            # Create user
            user_data = {
                "email": email,  # In real implementation, this would be email_hash
                "senha_hash": hashed_password,
                "role_id": role_id,
                "tipo_plano": "free"
            }
            user = await user_repo.create(user_data)

            # Log successful registration
            await audit_repo.log_security_event(
                event_type="user_registration",
                severity="low",
                executing_user=user.id,
                client_addr="unknown",
                details={"user_id": str(user.id)}
            )

            return user

    async def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """
        Authenticate a user with email and password.

        Args:
            email: User's email address
            password: User's plain text password

        Returns:
            User | None: Authenticated user or None if invalid credentials
        """
        from app.repo.role_repo import RoleRepository
        from app.db.session import AsyncSessionLocal

        async with AsyncSessionLocal() as session:
            user_repo = UserRepository(session)
            # In real implementation, we would lookup by email_hash
            # For simplicity in this scaffold, we'll use email directly
            # TODO: Implement proper email hashing for lookup
            user = await user_repo.get_by_email_hash(email)  # This needs proper email hashing

            if not user:
                # Log failed login attempt (non-existent user)
                audit_repo = AuditRepository(session)
                await audit_repo.log_security_event(
                    event_type="login_failed",
                    severity="medium",
                    client_addr="unknown",
                    details={"email": email, "reason": "user_not_found"}
                )
                return None

            # Verify password
            if not verify_password(password, user.senha_hash):
                # Log failed login attempt (wrong password)
                audit_repo = AuditRepository(session)
                await audit_repo.log_security_event(
                    event_type="login_failed",
                    severity="medium",
                    executing_user=user.id,
                    client_addr="unknown",
                    details={"user_id": str(user.id), "reason": "invalid_password"}
                )
                return None

            # Log successful login
            audit_repo = AuditRepository(session)
            await audit_repo.log_security_event(
                event_type="login_success",
                severity="low",
                executing_user=user.id,
                client_addr="unknown",
                details={"user_id": str(user.id)}
            )

            return user

    async def create_tokens(self, user: User) -> dict:
        """
        Create access and refresh tokens for a user.

        Args:
            user: User object

        Returns:
            dict: Contains access_token and refresh_token
        """
        # TODO: Get user's role and plan from database/relationships
        # For now, using placeholders
        access_token = create_access_token(
            subject=str(user.id),
            role="user_role",  # TODO: Get actual role
            tipo_plano=user.tipo_plano
        )
        refresh_token = create_refresh_token(
            subject=str(user.id)
        )

        return {
            "access_token": access_token,
            "refresh_token": refresh_token
        }

    async def refresh_token(self, refresh_token: str) -> dict:
        """
        Refresh access token using refresh token.

        Args:
            refresh_token: Valid refresh token

        Returns:
            dict: Contains new access_token and refresh_token

        Raises:
            ValueError: If refresh token is invalid or blacklisted
        """
        # Check if token is blacklisted
        if is_token_blacklisted(refresh_token):
            raise ValueError("Refresh token has been revoked")

        # Decode refresh token
        try:
            payload = decode_token(refresh_token)
            user_id = payload.get("sub")
            if not user_id:
                raise ValueError("Invalid token")
        except jwt.ExpiredSignatureError:
            raise ValueError("Refresh token has expired")
        except jwt.JWTError:
            raise ValueError("Invalid refresh token")

        # Get user
        from app.db.session import AsyncSessionLocal
        async with AsyncSessionLocal() as session:
            user_repo = UserRepository(session)
            user = await user_repo.get(UUID(user_id))
            if not user:
                raise ValueError("User not found")

            # Blacklist old refresh token
            add_token_to_blacklist(refresh_token)

            # Create new tokens
            new_tokens = await self.create_tokens(user)

            # Log token refresh
            audit_repo = AuditRepository(session)
            await audit_repo.log_security_event(
                event_type="token_refresh",
                severity="low",
                executing_user=user.id,
                client_addr="unknown",
                details={"user_id": str(user.id)}
            )

            return new_tokens

    async def logout_user(self, refresh_token: str) -> None:
        """
        Logout user by blacklisting refresh token.

        Args:
            refresh_token: Refresh token to blacklist
        """
        # Decode token to get user ID for audit
        try:
            payload = decode_token(refresh_token)
            user_id = payload.get("sub")
        except jwt.JWTError:
            user_id = None

        # Blacklist the token
        add_token_to_blacklist(refresh_token)

        # Log logout
        if user_id:
            from app.db.session import AsyncSessionLocal
            async with AsyncSessionLocal() as session:
                audit_repo = AuditRepository(session)
                await audit_repo.log_security_event(
                    event_type="user_logout",
                    severity="low",
                    executing_user=UUID(user_id) if user_id else None,
                    client_addr="unknown",
                    details={"user_id": user_id}
                )