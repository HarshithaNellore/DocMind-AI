from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from api.core.config import APISettings, get_api_settings
from api.core.security import TokenValidationError, decode_access_token
from api.dependencies.database import get_db
from auth.database import get_user_by_id
from auth.models import User
from utils.logger import set_log_context

_http_bearer = HTTPBearer(auto_error=False)


def _unauthorized(detail: str = "Not authenticated.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_http_bearer),
    db: Session = Depends(get_db),
    settings: APISettings = Depends(get_api_settings),
) -> User:
    """Validate Bearer JWT, attach user_id to request/log context, and return User."""
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not credentials.credentials
    ):
        raise _unauthorized("Missing or invalid Authorization header.")

    try:
        user_id = decode_access_token(credentials.credentials, settings)
    except TokenValidationError as exc:
        raise _unauthorized(str(exc)) from exc

    user = get_user_by_id(db, user_id)
    if user is None:
        raise _unauthorized("Authenticated user not found.")

    request.state.user_id = user.id
    set_log_context(user_id=user.id)
    return user
