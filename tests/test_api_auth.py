from datetime import timedelta
import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from api.core.config import APISettings
from api.core.security import create_access_token
from api.dependencies.database import get_db
from api.main import create_app
from auth import auth_handler
from auth.models import Base, User

TEST_JWT_SECRET = "test-only-super-strong-jwt-secret-key-with-at-least-32-chars"


@pytest.fixture
def auth_test_env():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    # Isolate login failure throttling state between tests
    with auth_handler._login_lock:
        auth_handler._login_failures.clear()

    settings = APISettings(
        app_env="test",
        jwt_secret_key=TEST_JWT_SECRET,
        jwt_algorithm="HS256",
        access_token_expire_minutes=60,
        _env_file=None,
    )
    app = create_app(settings=settings)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        yield client, settings, TestingSessionLocal


def _assert_no_sensitive_fields(raw_text: str, password: str | None = None):
    assert "password_hash" not in raw_text
    assert "$2b$" not in raw_text
    assert "$2a$" not in raw_text
    assert TEST_JWT_SECRET not in raw_text
    if password:
        assert password not in raw_text


def test_register_success_returns_jwt_and_safe_user(auth_test_env):
    client, _settings, _session_factory = auth_test_env
    password = "StrongPassword123!"

    response = client.post(
        "/api/auth/register",
        json={
            "username": "alice_dev",
            "email": "  Alice@Example.COM  ",
            "password": password,
        },
    )

    assert response.status_code == 201
    _assert_no_sensitive_fields(response.text, password)
    data = response.json()
    assert data["token_type"] == "bearer"
    assert isinstance(data["access_token"], str) and len(data["access_token"]) > 20
    assert data["expires_in"] == 3600
    assert data["user"]["username"] == "alice_dev"
    assert data["user"]["email"] == "alice@example.com"
    assert "id" in data["user"]


def test_register_accepts_name_alias(auth_test_env):
    client, _settings, _session_factory = auth_test_env
    response = client.post(
        "/api/auth/register",
        json={
            "name": "bob_smith",
            "email": "bob@example.com",
            "password": "StrongPassword123!",
        },
    )
    assert response.status_code == 201
    assert response.json()["user"]["username"] == "bob_smith"


def test_register_duplicate_email_is_rejected(auth_test_env):
    client, _settings, _session_factory = auth_test_env
    payload = {
        "username": "alice_one",
        "email": "alice@example.com",
        "password": "StrongPassword123!",
    }
    first = client.post("/api/auth/register", json=payload)
    assert first.status_code == 201

    duplicate = client.post(
        "/api/auth/register",
        json={
            "username": "alice_two",
            "email": "ALICE@example.com",
            "password": "StrongPassword123!",
        },
    )
    assert duplicate.status_code == 409
    assert "email" in duplicate.json()["detail"].lower()
    _assert_no_sensitive_fields(duplicate.text, payload["password"])


@pytest.mark.parametrize(
    "bad_payload",
    [
        {"username": "ab", "email": "user@example.com", "password": "StrongPassword123!"},
        {"username": "valid_user", "email": "not-an-email", "password": "StrongPassword123!"},
        {"username": "valid_user", "email": "user@example.com", "password": "short"},
        {"username": "valid_user", "email": "user@example.com", "password": "a" * 73},
    ],
)
def test_register_invalid_input_returns_422(auth_test_env, bad_payload):
    client, _settings, _session_factory = auth_test_env
    response = client.post("/api/auth/register", json=bad_payload)
    assert response.status_code == 422


def test_login_success_and_generic_invalid_credentials(auth_test_env):
    client, _settings, _session_factory = auth_test_env
    password = "StrongPassword123!"
    client.post(
        "/api/auth/register",
        json={"username": "carol", "email": "carol@example.com", "password": password},
    )

    ok = client.post(
        "/api/auth/login",
        json={"email": "CAROL@example.com", "password": password},
    )
    assert ok.status_code == 200
    _assert_no_sensitive_fields(ok.text, password)
    data = ok.json()
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "carol@example.com"
    assert data["user"]["last_login"] is not None

    wrong_pw = client.post(
        "/api/auth/login",
        json={"email": "carol@example.com", "password": "WrongPassword123!"},
    )
    unknown_email = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "WrongPassword123!"},
    )
    assert wrong_pw.status_code == 401
    assert unknown_email.status_code == 401
    # Generic error does not reveal whether the email exists
    assert wrong_pw.json()["detail"] == unknown_email.json()["detail"] == "Invalid email or password."


def test_login_throttling_blocks_after_five_failures(auth_test_env):
    client, _settings, _session_factory = auth_test_env
    password = "StrongPassword123!"
    client.post(
        "/api/auth/register",
        json={"username": "dave", "email": "dave@example.com", "password": password},
    )

    for _ in range(5):
        failed = client.post(
            "/api/auth/login",
            json={"email": "dave@example.com", "password": "WrongPassword123!"},
        )
        assert failed.status_code == 401

    # Even with the right password, the 6th attempt within 60s is throttled
    throttled = client.post(
        "/api/auth/login",
        json={"email": "dave@example.com", "password": password},
    )
    assert throttled.status_code == 401


def test_auth_me_requires_valid_jwt_and_rejects_invalid_or_expired_tokens(auth_test_env):
    client, settings, SessionLocal = auth_test_env
    reg = client.post(
        "/api/auth/register",
        json={
            "username": "erin",
            "email": "erin@example.com",
            "password": "StrongPassword123!",
        },
    )
    token = reg.json()["access_token"]
    user_id = reg.json()["user"]["id"]

    # Missing header
    assert client.get("/api/auth/me").status_code == 401

    # Valid JWT
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.headers.get("cache-control") == "no-store"
    assert me.headers.get("pragma") == "no-cache"
    assert me.json()["email"] == "erin@example.com"
    _assert_no_sensitive_fields(me.text)

    # Malformed token
    assert (
        client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-jwt"}).status_code
        == 401
    )

    # Unsigned (alg=none) JWT
    unsigned = jwt.encode({"sub": str(user_id), "type": "access"}, key=None, algorithm=None)
    assert (
        client.get("/api/auth/me", headers={"Authorization": f"Bearer {unsigned}"}).status_code
        == 401
    )

    # Expired JWT
    expired_token, _ = create_access_token(
        user_id,
        settings,
        expires_delta=timedelta(seconds=-10),
    )
    assert (
        client.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"}
        ).status_code
        == 401
    )

    # Deleted / nonexistent user
    with SessionLocal() as db:
        user_row = db.query(User).filter(User.id == user_id).first()
        db.delete(user_row)
        db.commit()

    assert (
        client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code
        == 401
    )


def test_logout_contract_is_stateless_client_token_removal(auth_test_env):
    client, _settings, _session_factory = auth_test_env
    reg = client.post(
        "/api/auth/register",
        json={
            "username": "frank",
            "email": "frank@example.com",
            "password": "StrongPassword123!",
        },
    )
    token = reg.json()["access_token"]

    logout_res = client.post(
        "/api/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert logout_res.status_code == 200
    assert logout_res.json()["revoked_server_side"] is False

    # After client removes the token, /api/auth/me returns 401
    assert client.get("/api/auth/me").status_code == 401

    # Stateless contract: an unrevoked token remains cryptographically valid until expiry
    replay = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert replay.status_code == 200


def test_production_rejects_insecure_jwt_secret_and_bad_algorithm():
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        create_app(
            APISettings(
                app_env="production",
                jwt_secret_key="replace_with_a_long_random_secret",
                _env_file=None,
            )
        )

    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        create_app(
            APISettings(
                app_env="production",
                jwt_secret_key="short",
                _env_file=None,
            )
        )

    with pytest.raises(RuntimeError, match="JWT_ALGORITHM"):
        create_app(
            APISettings(
                app_env="production",
                jwt_secret_key=TEST_JWT_SECRET,
                jwt_algorithm="none",
                _env_file=None,
            )
        )
