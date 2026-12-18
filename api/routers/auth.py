from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from api.core.config import APISettings, get_api_settings
from api.core.rate_limit import rate_limit_dependency
from api.dependencies.auth import get_current_user
from api.dependencies.database import get_db
from api.schemas.auth import (
    LoginRequest,
    LogoutResponse,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from api.services.auth_service import authenticate_account, register_account
from auth.models import User

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
    settings: APISettings = Depends(get_api_settings),
    _rate_limit: None = Depends(rate_limit_dependency("auth_register", "rate_limit_auth_per_minute")),
) -> TokenResponse:
    """Create a user account and return a JWT access token with safe user info."""
    return register_account(payload, db, settings)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate with email and password",
)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
    settings: APISettings = Depends(get_api_settings),
    _rate_limit: None = Depends(rate_limit_dependency("auth_login", "rate_limit_auth_per_minute")),
) -> TokenResponse:
    """Verify credentials and return a JWT access token with safe user info."""
    return authenticate_account(payload, db, settings)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get authenticated user profile",
)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Return the authenticated user's safe profile from the validated JWT."""
    return UserResponse.model_validate(current_user)


@router.post(
    "/logout",
    response_model=LogoutResponse,
    summary="Stateless JWT logout confirmation",
)
def logout() -> LogoutResponse:
    """
    Acknowledge logout for stateless JWT access tokens.

    Tokens are not revoked server-side in this phase; clients must remove the
    stored access token on logout.
    """
    return LogoutResponse(
        detail="Logged out successfully. Client must discard the access token.",
        revoked_server_side=False,
    )
