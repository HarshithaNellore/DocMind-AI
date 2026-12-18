from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from jwt import InvalidTokenError
from api.core.config import ALLOWED_JWT_ALGORITHMS, APISettings


class TokenValidationError(Exception):
    """Raised when an access token is missing required claims, malformed, or expired."""


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt (matching auth/database.py)."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    if not plain_password or not hashed_password:
        return False
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


def extract_bearer_token(authorization_header: str | None) -> str | None:
    """Extract a Bearer token from an Authorization header."""
    if not authorization_header:
        return None
    scheme, _, token = authorization_header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def create_access_token(
    user_id: int,
    settings: APISettings,
    expires_delta: timedelta | None = None,
) -> tuple[str, int]:
    """Create a signed HS* JWT access token with user ID subject and expiration."""
    secret = settings.resolve_jwt_secret()
    if settings.jwt_algorithm not in ALLOWED_JWT_ALGORITHMS:
        raise ValueError("Unsupported JWT signing algorithm.")

    now = datetime.now(timezone.utc)
    lifetime = expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    exp = now + lifetime

    payload = {
        "sub": str(user_id),
        "type": "access",
        "iat": now,
        "exp": exp,
    }
    token = jwt.encode(payload, secret, algorithm=settings.jwt_algorithm)
    return token, max(1, int(lifetime.total_seconds()))


def decode_access_token(token: str, settings: APISettings) -> int:
    """Validate signature, algorithm, expiration, and subject; return authenticated user ID."""
    if not token or not token.strip():
        raise TokenValidationError("Missing access token.")

    secret = settings.resolve_jwt_secret()
    if settings.jwt_algorithm not in ALLOWED_JWT_ALGORITHMS:
        raise TokenValidationError("Invalid JWT algorithm configuration.")

    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "sub", "iat", "type"]},
        )
    except InvalidTokenError as exc:
        raise TokenValidationError("Invalid or expired access token.") from exc

    if payload.get("type") != "access":
        raise TokenValidationError("Invalid token type.")

    subject = payload.get("sub")
    try:
        user_id = int(subject)
    except (TypeError, ValueError) as exc:
        raise TokenValidationError("Invalid token subject.") from exc

    if user_id <= 0:
        raise TokenValidationError("Invalid token subject.")

    return user_id
