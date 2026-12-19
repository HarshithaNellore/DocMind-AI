from functools import lru_cache
import secrets
from typing import Literal
from pydantic import PrivateAttr
from pydantic_settings import BaseSettings, SettingsConfigDict
from config.settings import APP_NAME, APP_VERSION, MYSQL_URL
from utils.logger import get_logger

logger = get_logger(__name__)

ALLOWED_JWT_ALGORITHMS = {"HS256", "HS384", "HS512"}
INSECURE_JWT_SECRETS = {
    "",
    "replace_with_a_long_random_secret",
    "changeme",
    "secret",
    "dev-secret",
    "development-secret",
    "your-secret-key",
}


class APISettings(BaseSettings):
    """Environment-driven settings for the FastAPI application layer."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = f"{APP_NAME} API"
    app_version: str = APP_VERSION
    app_env: Literal["development", "production", "test"] = "development"
    api_prefix: str = "/api"

    # Logging & observability
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    log_format: Literal["text", "json"] = "text"

    # Comma-separated allowed origins (e.g. "http://localhost:5173,http://127.0.0.1:5173")
    cors_origins: str = ""

    # JWT configuration
    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Upstream LLM timeouts & transient retry settings
    gemini_timeout_seconds: int = 45
    gemini_max_retries: int = 2

    # Embedding lifecycle
    preload_embeddings: bool = True

    # In-process sliding-window rate limits (per minute)
    rate_limit_enabled: bool = True
    rate_limit_auth_per_minute: int = 20
    rate_limit_upload_per_minute: int = 20
    rate_limit_chat_per_minute: int = 30

    _ephemeral_dev_secret: str | None = PrivateAttr(default=None)

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def cors_origins_list(self) -> list[str]:
        raw = self.cors_origins.strip()
        if raw:
            return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]
        if self.is_production:
            return []
        return [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]

    def validate_jwt_configuration(self) -> None:
        """Ensure JWT algorithm, expiration, and secret strength are valid for the active environment."""
        if self.jwt_algorithm not in ALLOWED_JWT_ALGORITHMS:
            raise RuntimeError(
                f"Unsupported JWT_ALGORITHM '{self.jwt_algorithm}'. Allowed: {sorted(ALLOWED_JWT_ALGORITHMS)}"
            )
        if self.access_token_expire_minutes < 1:
            raise RuntimeError("ACCESS_TOKEN_EXPIRE_MINUTES must be at least 1.")

        raw_secret = (self.jwt_secret_key or "").strip()
        is_insecure = raw_secret.casefold() in INSECURE_JWT_SECRETS or len(raw_secret) < 32

        if self.is_production and is_insecure:
            raise RuntimeError(
                "JWT_SECRET_KEY must be set to a strong random secret (at least 32 characters) in production."
            )

        if is_insecure and self._ephemeral_dev_secret is None:
            self._ephemeral_dev_secret = secrets.token_urlsafe(48)
            logger.warning(
                "JWT_SECRET_KEY is not configured or uses a placeholder; using an ephemeral per-process %s secret.",
                self.app_env,
            )

    def validate_production_configuration(self) -> None:
        """Validate critical configuration before serving traffic."""
        self.validate_jwt_configuration()
        if self.gemini_timeout_seconds < 5:
            raise RuntimeError("GEMINI_TIMEOUT_SECONDS must be at least 5 seconds.")
        if self.gemini_max_retries < 0 or self.gemini_max_retries > 5:
            raise RuntimeError("GEMINI_MAX_RETRIES must be between 0 and 5.")

        if self.is_production:
            origins = self.cors_origins_list
            if not origins or "*" in origins:
                raise RuntimeError(
                    "CORS_ORIGINS must specify explicit allowed origin(s) in production (wildcards are disallowed)."
                )
            if MYSQL_URL.strip().lower().startswith("sqlite"):
                raise RuntimeError("Production environment cannot use SQLite; configure MYSQL_URL for MySQL.")

    def resolve_jwt_secret(self) -> str:
        """Return the validated JWT signing secret (ephemeral CSPRNG fallback outside production)."""
        self.validate_jwt_configuration()
        raw_secret = (self.jwt_secret_key or "").strip()
        if raw_secret.casefold() not in INSECURE_JWT_SECRETS and len(raw_secret) >= 32:
            return raw_secret
        if self._ephemeral_dev_secret is None:
            raise RuntimeError("JWT secret could not be resolved.")
        return self._ephemeral_dev_secret


@lru_cache
def get_api_settings() -> APISettings:
    """Return cached API settings instance."""
    return APISettings()
