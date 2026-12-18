import importlib
import sys
from unittest.mock import MagicMock, patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from auth.models import Base
from api.core.security import extract_bearer_token, hash_password, verify_password


def test_backend_modules_import_without_streamlit_runtime():
    """Core backend modules must import cleanly without loading Streamlit."""
    for module_name in ["auth.auth_handler", "rag.embeddings"]:
        sys.modules.pop(module_name, None)

    streamlit_was_loaded = "streamlit" in sys.modules
    auth_handler = importlib.import_module("auth.auth_handler")
    embeddings = importlib.import_module("rag.embeddings")

    assert hasattr(auth_handler, "verify_user_credentials")
    assert hasattr(auth_handler, "register_user")
    assert hasattr(embeddings, "get_embeddings")
    assert "st" not in vars(auth_handler)
    assert "st" not in vars(embeddings)
    if not streamlit_was_loaded:
        assert "streamlit" not in sys.modules


def test_auth_handler_register_and_verify_without_streamlit():
    from auth import auth_handler

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    with TestingSessionLocal() as db:
        ok, msg = auth_handler.register_user(
            "alice_dev",
            "alice@example.com",
            "short",
            db=db,
        )
        assert ok is False
        assert "12 characters" in msg

        ok, msg = auth_handler.register_user(
            "alice_dev",
            "alice@example.com",
            "StrongPassphrase123!",
            db=db,
        )
        assert ok is True
        assert "Registration successful" in msg

        user = auth_handler.verify_user_credentials(
            "alice_dev",
            "StrongPassphrase123!",
            db=db,
        )
        assert user is not None
        assert user.username == "alice_dev"

        bad_user = auth_handler.verify_user_credentials(
            "alice_dev",
            "WrongPassphrase123!",
            db=db,
        )
        assert bad_user is None


def test_embeddings_singleton_reuses_instance():
    from rag import embeddings

    embeddings.clear_embeddings_cache()
    fake_instance = MagicMock()

    with patch("rag.embeddings.HuggingFaceEmbeddings", return_value=fake_instance) as mock_cls:
        first = embeddings.get_embeddings()
        second = embeddings.get_embeddings()

    assert first is fake_instance
    assert second is first
    mock_cls.assert_called_once()
    embeddings.clear_embeddings_cache()


def test_security_helpers():
    hashed = hash_password("MySecurePass123!")
    assert verify_password("MySecurePass123!", hashed) is True
    assert verify_password("WrongPass123!", hashed) is False
    assert extract_bearer_token("Bearer abc.def.ghi") == "abc.def.ghi"
    assert extract_bearer_token("Basic xyz") is None
    assert extract_bearer_token(None) is None


def test_streamlit_entrypoint_remains_importable():
    """Existing Streamlit entrypoint and UI modules must remain intact and importable."""
    app_module = importlib.import_module("app")
    assert hasattr(app_module, "main")
