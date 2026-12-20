from contextlib import asynccontextmanager
import re
import time
import uuid
from fastapi import FastAPI, Request, status
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from api.core.config import APISettings, get_api_settings
from api.routers import auth, chat, documents, health
from auth.database import engine
from rag.embeddings import preload_embeddings
from utils.logger import clear_log_context, configure_logging, get_logger, set_log_context

logger = get_logger(__name__)
_VALID_REQ_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


@asynccontextmanager
async def lifespan(application: FastAPI):
    settings: APISettings = application.state.settings
    settings.validate_production_configuration()
    logger.info("Starting %s (%s)", settings.app_name, settings.app_env)
    if settings.preload_embeddings:
        try:
            await run_in_threadpool(preload_embeddings)
        except Exception:
            logger.error(
                "Embedding preload failed during startup; readiness will report unavailable.",
                exc_info=True,
            )
    yield
    logger.info("Shutting down %s; disposing SQLAlchemy connection pool", settings.app_name)
    try:
        engine.dispose()
    except Exception:
        logger.warning("Error while disposing database engine during shutdown.", exc_info=True)


def create_app(settings: APISettings | None = None) -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    resolved_settings = settings or get_api_settings()
    configure_logging(resolved_settings.log_level, resolved_settings.log_format)
    resolved_settings.validate_production_configuration()

    application = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        lifespan=lifespan,
        docs_url=None if resolved_settings.is_production else "/api/docs",
        redoc_url=None if resolved_settings.is_production else "/api/redoc",
        openapi_url=None if resolved_settings.is_production else "/api/openapi.json",
    )
    application.state.settings = resolved_settings

    # Ensure Depends(get_api_settings) inside routes uses injected settings when provided (e.g. tests).
    if settings is not None:
        application.dependency_overrides[get_api_settings] = lambda: resolved_settings

    @application.middleware("http")
    async def request_context_middleware(request: Request, call_next):
        incoming_req_id = (request.headers.get("X-Request-ID") or "").strip()
        request_id = (
            incoming_req_id
            if incoming_req_id and _VALID_REQ_ID_PATTERN.fullmatch(incoming_req_id)
            else uuid.uuid4().hex
        )
        request.state.request_id = request_id
        set_log_context(request_id=request_id)
        t0 = time.perf_counter()

        try:
            response = await call_next(request)
        except Exception:
            duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            logger.exception(
                "Unhandled request error method=%s path=%s status=500 duration_ms=%.2f",
                request.method,
                request.url.path,
                duration_ms,
            )
            response = JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "detail": "An unexpected internal error occurred.",
                    "request_id": request_id,
                },
            )
        else:
            duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            req_user_id = getattr(request.state, "user_id", None)
            if req_user_id is not None:
                set_log_context(user_id=req_user_id)
            logger.info(
                "HTTP request method=%s path=%s status=%s duration_ms=%.2f",
                request.method,
                request.url.path,
                response.status_code,
                duration_ms,
            )
        finally:
            clear_log_context()

        response.headers["X-Request-ID"] = request_id
        if request.url.path.startswith(f"{resolved_settings.api_prefix}/auth"):
            response.headers["Cache-Control"] = "no-store"
            response.headers["Pragma"] = "no-cache"
        return response

    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
    )

    application.include_router(health.router, prefix=resolved_settings.api_prefix)
    application.include_router(auth.router, prefix=resolved_settings.api_prefix)
    application.include_router(documents.router, prefix=resolved_settings.api_prefix)
    application.include_router(chat.router, prefix=resolved_settings.api_prefix)
    return application


app = create_app()
