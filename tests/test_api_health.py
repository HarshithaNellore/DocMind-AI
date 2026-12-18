from unittest.mock import MagicMock
from fastapi.testclient import TestClient
from api.core.config import APISettings
from api.dependencies.database import get_db
from api.main import create_app


def _make_test_app(
    app_env: str = "development",
    cors_origins: str = "",
    jwt_secret_key: str = "test-only-super-strong-jwt-secret-key-with-at-least-32-chars",
):
    settings = APISettings(
        app_env=app_env,
        cors_origins=cors_origins,
        jwt_secret_key=jwt_secret_key,
        _env_file=None,
    )
    return create_app(settings=settings), settings


def test_health_liveness_endpoint():
    app, _ = _make_test_app()
    with TestClient(app) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "DocMind AI API"
    assert payload["environment"] == "development"
    assert "version" in payload
    assert "timestamp" in payload


def test_health_readiness_when_database_is_available():
    app, _ = _make_test_app()
    mock_db = MagicMock()
    mock_db.execute.return_value = 1

    def override_get_db():
        yield mock_db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        response = client.get("/api/health/ready")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ready"
    assert payload["checks"]["database"]["status"] == "ok"
    mock_db.execute.assert_called_once()


def test_health_readiness_when_database_is_unavailable_masks_internal_details():
    app, _ = _make_test_app()
    mock_db = MagicMock()
    mock_db.execute.side_effect = RuntimeError(
        "mysql+pymysql://supersecretuser:supersecretpass@internal-db:3306/docmind_db"
    )

    def override_get_db():
        yield mock_db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        response = client.get("/api/health/ready")

    assert response.status_code == 503
    payload = response.json()
    assert payload["status"] == "not_ready"
    assert payload["checks"]["database"]["status"] == "unavailable"

    raw_body = response.text
    assert "supersecretuser" not in raw_body
    assert "supersecretpass" not in raw_body
    assert "internal-db" not in raw_body
    assert "RuntimeError" not in raw_body


def test_cors_allows_react_dev_origin_and_blocks_unknown_origin():
    app, _ = _make_test_app(app_env="development")
    with TestClient(app) as client:
        allowed = client.options(
            "/api/health",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
            },
        )
        blocked = client.options(
            "/api/health",
            headers={
                "Origin": "https://untrusted.example.com",
                "Access-Control-Request-Method": "GET",
            },
        )

    assert allowed.status_code == 200
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert blocked.headers.get("access-control-allow-origin") is None


def test_production_config_separates_cors_and_disables_docs(monkeypatch):
    monkeypatch.setattr(
        "api.core.config.MYSQL_URL",
        "mysql+pymysql://docmind_app:pass@localhost:3306/docmind_db",
    )
    app, settings = _make_test_app(
        app_env="production",
        cors_origins="https://app.docmind.example/",
    )
    assert settings.is_production is True
    assert settings.cors_origins_list == ["https://app.docmind.example"]
    assert app.docs_url is None
    assert app.openapi_url is None
