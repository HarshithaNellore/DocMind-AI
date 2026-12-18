"""FastAPI dependency providers."""

from api.dependencies.auth import get_current_user
from api.dependencies.database import get_db

__all__ = ["get_current_user", "get_db"]
