from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from api.core.config import APISettings
from api.core.security import create_access_token
from api.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from auth.auth_handler import register_and_get_user, verify_user_credentials_by_email


def register_account(
    payload: RegisterRequest,
    db: Session,
    settings: APISettings,
) -> TokenResponse:
    """Create a new user account and issue an initial JWT access token."""
    success, message, user = register_and_get_user(
        payload.username,
        payload.email,
        payload.password,
        db=db,
    )
    if not success or user is None:
        status_code = (
            status.HTTP_409_CONFLICT
            if "already exists" in message.lower()
            else status.HTTP_400_BAD_REQUEST
        )
        raise HTTPException(status_code=status_code, detail=message)

    access_token, expires_in = create_access_token(user.id, settings)
    return TokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )


def authenticate_account(
    payload: LoginRequest,
    db: Session,
    settings: APISettings,
) -> TokenResponse:
    """Verify user credentials via email and issue a JWT access token."""
    user = verify_user_credentials_by_email(
        payload.email,
        payload.password,
        db=db,
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token, expires_in = create_access_token(user.id, settings)
    return TokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )
