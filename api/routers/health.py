from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session
from api.core.config import APISettings, get_api_settings
from api.dependencies.database import get_db
from api.schemas.health import HealthResponse, ReadinessResponse
from api.services.health_service import get_liveness_status, get_readiness_status

router = APIRouter(prefix="/health", tags=["Health"])


@router.get(
    "",
    response_model=HealthResponse,
    summary="API liveness check",
)
def health_check(
    settings: APISettings = Depends(get_api_settings),
) -> HealthResponse:
    """Confirm the FastAPI process is running."""
    return get_liveness_status(settings)


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="API readiness check",
)
def readiness_check(
    response: Response,
    db: Session = Depends(get_db),
    settings: APISettings = Depends(get_api_settings),
) -> ReadinessResponse:
    """Verify required backend infrastructure (MySQL, ChromaDB, and embeddings) is ready."""
    payload, is_ready = get_readiness_status(db, settings=settings)
    if not is_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return payload
