from datetime import datetime, timezone
from sqlalchemy import text
from sqlalchemy.orm import Session
from api.core.config import APISettings
from api.schemas.health import DependencyCheck, HealthResponse, ReadinessResponse
from rag.vector_store import chroma_healthcheck
from utils.logger import get_logger

logger = get_logger(__name__)


def check_database_readiness(db: Session) -> bool:
    """Verify relational database connectivity without exposing credentials or stack traces."""
    try:
        db.execute(text("SELECT 1"))
        return True
    except Exception:
        logger.warning("Readiness database check failed.", exc_info=True)
        return False


def get_liveness_status(settings: APISettings) -> HealthResponse:
    """Return lightweight API liveness status."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=datetime.now(timezone.utc),
    )


def get_readiness_status(db: Session) -> tuple[ReadinessResponse, bool]:
    """Check required infrastructure readiness and return (payload, is_ready)."""
    db_ok = check_database_readiness(db)
    chroma_ok = chroma_healthcheck()
    is_ready = db_ok and chroma_ok

    payload = ReadinessResponse(
        status="ready" if is_ready else "not_ready",
        checks={
            "database": DependencyCheck(status="ok" if db_ok else "unavailable"),
            "vector_store": DependencyCheck(status="ok" if chroma_ok else "unavailable"),
        },
        timestamp=datetime.now(timezone.utc),
    )
    return payload, is_ready
