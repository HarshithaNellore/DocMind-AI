from concurrent.futures import ThreadPoolExecutor
import time
import chromadb
from fastapi.testclient import TestClient
from langchain_core.documents import Document as LCDocument
import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from api.core.config import APISettings
from api.dependencies.database import get_db
from api.main import create_app
from auth.migrate import run_schema_migrations
from auth.models import Base, ChatCitation, ChatMessage, ChatSession, Document as DBDocument
from document_processing import processor as processor_module
from rag import embeddings as embeddings_module
from rag import migration as migration_module
from rag import retriever as retriever_module
from rag import vector_store as vector_store_module

TEST_JWT_SECRET = "test-only-super-strong-jwt-secret-key-with-at-least-32-chars"


class _DeterministicEmbeddings:
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.2, 0.1, 0.0] if "alpha" in t.lower() else [0.1, 1.0, 0.2, 0.0] for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


@pytest.fixture
def hardened_env(tmp_path, monkeypatch):
    upload_dir = tmp_path / "uploads"
    chroma_dir = tmp_path / "chroma"
    upload_dir.mkdir()
    chroma_dir.mkdir()

    monkeypatch.setattr(processor_module, "UPLOAD_DIR", str(upload_dir))
    monkeypatch.setattr("api.services.document_service.UPLOAD_DIR", str(upload_dir))
    monkeypatch.setattr(migration_module, "UPLOAD_DIR", str(upload_dir))

    isolated_chroma = chromadb.PersistentClient(path=str(chroma_dir))
    monkeypatch.setattr(vector_store_module, "chroma_client", isolated_chroma)
    monkeypatch.setattr(retriever_module, "chroma_client", isolated_chroma)
    monkeypatch.setattr(migration_module, "chroma_client", isolated_chroma)
    monkeypatch.setattr(vector_store_module, "get_embeddings", lambda: _DeterministicEmbeddings())

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    settings = APISettings(
        app_env="test",
        jwt_secret_key=TEST_JWT_SECRET,
        jwt_algorithm="HS256",
        access_token_expire_minutes=60,
        gemini_timeout_seconds=15,
        gemini_max_retries=2,
        rate_limit_enabled=True,
        rate_limit_chat_per_minute=20,
        rate_limit_upload_per_minute=20,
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
        yield client, TestingSessionLocal, isolated_chroma, settings, app


def _register(client: TestClient, username: str, email: str) -> tuple[int, dict[str, str]]:
    res = client.post(
        "/api/auth/register",
        json={"username": username, "email": email, "password": "StrongPassword123!"},
    )
    assert res.status_code == 201
    return res.json()["user"]["id"], {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_duplicate_filename_isolation_reindex_and_legacy_backfill(hardened_env, monkeypatch):
    client, SessionLocal, isolated_chroma, _settings, _app = hardened_env
    user1_id, h1 = _register(client, "dup_owner", "dup@example.com")
    _user2_id, h2 = _register(client, "other_viewer", "other_viewer@example.com")

    # Upload two distinct documents with the exact same display filename "report.txt"
    up1 = client.post(
        "/api/documents/upload",
        headers=h1,
        files={"file": ("report.txt", b"Alpha quarter revenue reached 12 million.", "text/plain")},
    )
    up2 = client.post(
        "/api/documents/upload",
        headers=h1,
        files={"file": ("report.txt", b"Beta quarter expenses stayed under 3 million.", "text/plain")},
    )
    assert up1.status_code == 201
    assert up2.status_code == 201
    doc1_id = up1.json()["document"]["id"]
    doc2_id = up2.json()["document"]["id"]
    assert doc1_id != doc2_id

    # Verify ChromaDB chunks carry unique document_id metadata
    col = isolated_chroma.get_collection(f"user_{user1_id}_collection")
    doc1_chunks = col.get(where={"document_id": doc1_id})
    doc2_chunks = col.get(where={"document_id": doc2_id})
    assert len(doc1_chunks["ids"]) == 1
    assert len(doc2_chunks["ids"]) == 1

    # Verify document_id retrieval filters cleanly even if source filename were identical
    r1 = retriever_module.get_retriever(user1_id, document_id=doc1_id).invoke("quarter")
    r2 = retriever_module.get_retriever(user1_id, document_id=doc2_id).invoke("quarter")
    assert len(r1) == 1 and "Alpha quarter" in r1[0].page_content
    assert len(r2) == 1 and "Beta quarter" in r2[0].page_content

    # Re-indexing doc1 must not create duplicate vectors
    with SessionLocal() as db:
        count = migration_module.reindex_document_vectors(db, user1_id, doc1_id)
    assert count == 1
    assert len(col.get(where={"document_id": doc1_id})["ids"]) == 1

    # Delete doc1 and confirm doc2 vectors & MySQL record stay intact
    assert client.delete(f"/api/documents/{doc1_id}", headers=h1).status_code == 200
    assert len(col.get(where={"document_id": doc1_id})["ids"]) == 0
    assert len(col.get(where={"document_id": doc2_id})["ids"]) == 1
    assert client.get(f"/api/documents/{doc2_id}", headers=h1).status_code == 200

    # Cross-user cannot retrieve doc2
    assert retriever_module.get_retriever(_user2_id, document_id=doc2_id).invoke("Beta") == []
    assert client.get(f"/api/documents/{doc2_id}", headers=h2).status_code == 404

    # Test non-destructive legacy vector backfill (source-only chunk -> document_id added)
    with SessionLocal() as db:
        legacy_doc = DBDocument(
            filename="legacy_only.txt",
            original_name="legacy_only.txt",
            file_type="txt",
            file_size=0.01,
            page_count=None,
            user_id=user1_id,
        )
        db.add(legacy_doc)
        db.commit()
        db.refresh(legacy_doc)
        legacy_id = legacy_doc.id

    vector_store_module.add_documents(
        user1_id,
        [LCDocument(page_content="Legacy unindexed text", metadata={"source": "legacy_only.txt", "chunk_index": 0})],
    )
    assert vector_store_module.has_document_id_vectors(user1_id, legacy_id) is False
    with SessionLocal() as db:
        stats = migration_module.backfill_document_ids(db, user_id=user1_id)
    assert stats["updated_chunks"] >= 1
    assert vector_store_module.has_document_id_vectors(user1_id, legacy_id) is True


def test_transient_llm_retry_and_citation_persistence(hardened_env, monkeypatch):
    client, SessionLocal, _chroma, _settings, _app = hardened_env
    _u1, h1 = _register(client, "retry_user", "retry@example.com")

    up = client.post(
        "/api/documents/upload",
        headers=h1,
        files={"file": ("policy.txt", b"Alpha policy states backups run every 6 hours.", "text/plain")},
    )
    doc_id = up.json()["document"]["id"]

    # 1. Transient 503 followed by success on retry 2 -> succeeds with single persisted turn
    attempts = {"count": 0}

    def _flaky_rag_chain(retriever):
        class _Chain:
            def invoke(self, inputs):
                attempts["count"] += 1
                if attempts["count"] == 1:
                    raise RuntimeError("503 UNAVAILABLE temporary spike")
                docs = retriever.invoke(inputs["input"])
                return {"context": docs, "answer": "Backups run every 6 hours."}

        return _Chain()

    monkeypatch.setattr("api.services.chat_service.get_conversational_rag_chain", _flaky_rag_chain)
    res = client.post(
        f"/api/chat/{doc_id}/messages",
        headers=h1,
        json={"message": "How often do backups run?"},
    )
    assert res.status_code == 200
    assert attempts["count"] == 2
    assert len(res.json()["sources"]) == 1
    assert res.json()["sources"][0]["document_id"] == doc_id

    # Verify citations persisted and restored on GET /history
    hist = client.get(f"/api/chat/{doc_id}/history", headers=h1)
    assert hist.status_code == 200
    msgs = hist.json()["messages"]
    assert len(msgs) == 2
    assert msgs[0]["sources"] == []
    assert len(msgs[1]["sources"]) == 1
    assert msgs[1]["sources"][0]["document_name"] == "policy.txt"
    assert "backups run every 6 hours" in msgs[1]["sources"][0]["excerpt"].lower()

    # Legacy ChatMessage without ChatCitation rows must return empty sources (not invented)
    with SessionLocal() as db:
        session = db.query(ChatSession).filter(ChatSession.document_id == doc_id).first()
        old_msg = ChatMessage(session_id=session.id, role="assistant", content="Legacy answer")
        db.add(old_msg)
        db.commit()
    hist_with_legacy = client.get(f"/api/chat/{doc_id}/history", headers=h1)
    assert hist_with_legacy.json()["messages"][-1]["sources"] == []

    # Clear history cascades ChatCitation rows cleanly
    assert client.delete(f"/api/chat/{doc_id}/history", headers=h1).status_code == 200
    with SessionLocal() as db:
        assert db.query(ChatMessage).count() == 0
        assert db.query(ChatCitation).count() == 0

    # 2. Permanent ValueError must NOT be retried
    perm_attempts = {"count": 0}

    def _perm_fail_chain(_retriever):
        class _Chain:
            def invoke(self, _inputs):
                perm_attempts["count"] += 1
                raise ValueError("Invalid configuration")

        return _Chain()

    monkeypatch.setattr("api.services.chat_service.get_conversational_rag_chain", _perm_fail_chain)
    fail_res = client.post(
        f"/api/chat/{doc_id}/messages",
        headers=h1,
        json={"message": "Should fail without retry"},
    )
    assert fail_res.status_code == 503
    assert perm_attempts["count"] == 1


def test_request_id_header_rate_limiting_and_readiness_checks(hardened_env, monkeypatch):
    client, _SessionLocal, _chroma, settings, _app = hardened_env
    _u1, h1 = _register(client, "rl_user", "rl@example.com")

    # Request ID header echoed and generated
    r_custom = client.get("/api/health", headers={"X-Request-ID": "trace-abc-123"})
    assert r_custom.status_code == 200
    assert r_custom.headers.get("X-Request-ID") == "trace-abc-123"

    r_ready = client.get("/api/health/ready")
    assert r_ready.status_code == 200
    assert r_ready.json()["checks"]["database"]["status"] == "ok"
    assert r_ready.json()["checks"]["vector_store"]["status"] == "ok"

    # Rate limit triggers 429 cleanly
    settings.rate_limit_chat_per_minute = 2
    up = client.post(
        "/api/documents/upload",
        headers=h1,
        files={"file": ("rl.txt", b"Alpha rate limit text.", "text/plain")},
    )
    doc_id = up.json()["document"]["id"]
    monkeypatch.setattr(
        "api.services.chat_service.get_conversational_rag_chain",
        lambda r: type("_C", (), {"invoke": lambda _s, i: {"context": r.invoke(i["input"]), "answer": "ok"}})(),
    )
    assert client.post(f"/api/chat/{doc_id}/messages", headers=h1, json={"message": "1"}).status_code == 200
    assert client.post(f"/api/chat/{doc_id}/messages", headers=h1, json={"message": "2"}).status_code == 200
    throttled = client.post(f"/api/chat/{doc_id}/messages", headers=h1, json={"message": "3"})
    assert throttled.status_code == 429
    assert int(throttled.headers["Retry-After"]) >= 1


def test_production_config_validation_rejects_wildcard_cors_and_sqlite(monkeypatch):
    monkeypatch.setattr("api.core.config.MYSQL_URL", "sqlite:///:memory:")
    with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
        create_app(
            APISettings(
                app_env="production",
                jwt_secret_key=TEST_JWT_SECRET,
                cors_origins="*",
                _env_file=None,
            )
        )
    with pytest.raises(RuntimeError, match="SQLite"):
        create_app(
            APISettings(
                app_env="production",
                jwt_secret_key=TEST_JWT_SECRET,
                cors_origins="https://app.docmind.example",
                _env_file=None,
            )
        )


def test_concurrent_uploads_and_chat_requests(tmp_path, monkeypatch):
    upload_dir = tmp_path / "conc_uploads"
    chroma_dir = tmp_path / "conc_chroma"
    upload_dir.mkdir()
    chroma_dir.mkdir()

    monkeypatch.setattr(processor_module, "UPLOAD_DIR", str(upload_dir))
    monkeypatch.setattr("api.services.document_service.UPLOAD_DIR", str(upload_dir))

    isolated_chroma = chromadb.PersistentClient(path=str(chroma_dir))
    monkeypatch.setattr(vector_store_module, "chroma_client", isolated_chroma)
    monkeypatch.setattr(retriever_module, "chroma_client", isolated_chroma)
    monkeypatch.setattr(vector_store_module, "get_embeddings", lambda: _DeterministicEmbeddings())

    db_file = tmp_path / "concurrent.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False, "timeout": 30},
    )
    with engine.connect() as conn:
        conn.exec_driver_sql("PRAGMA journal_mode=WAL")
    Base.metadata.create_all(bind=engine)
    ConcSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    settings = APISettings(
        app_env="test",
        jwt_secret_key=TEST_JWT_SECRET,
        rate_limit_enabled=False,
        _env_file=None,
    )
    app = create_app(settings=settings)

    def override_get_db():
        db = ConcSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        _u1, h1 = _register(client, "conc_user", "conc@example.com")

        monkeypatch.setattr(
            "api.services.chat_service.get_conversational_rag_chain",
            lambda r: type(
                "_FastChain",
                (),
                {"invoke": lambda _s, i: {"context": r.invoke(i["input"]), "answer": f"Ans: {i['input']}"}},
            )(),
        )

        def _upload(idx: int):
            return client.post(
                "/api/documents/upload",
                headers=h1,
                files={"file": (f"doc_{idx}.txt", f"Alpha concurrent content {idx}".encode(), "text/plain")},
            )

        t0 = time.perf_counter()
        with ThreadPoolExecutor(max_workers=4) as pool:
            upload_results = list(pool.map(_upload, range(4)))
        upload_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        assert all(r.status_code == 201 for r in upload_results)

        doc_id = upload_results[0].json()["document"]["id"]

        def _chat(idx: int):
            return client.post(
                f"/api/chat/{doc_id}/messages",
                headers=h1,
                json={"message": f"Question {idx}"},
            )

        t1 = time.perf_counter()
        with ThreadPoolExecutor(max_workers=4) as pool:
            chat_results = list(pool.map(_chat, range(6)))
        chat_ms = round((time.perf_counter() - t1) * 1000.0, 2)
        assert all(r.status_code == 200 for r in chat_results)
        hist = client.get(f"/api/chat/{doc_id}/history", headers=h1)
        assert len(hist.json()["messages"]) == 12
        print(f"CONCURRENCY_BENCHMARK upload_4_ms={upload_ms} chat_6_ms={chat_ms}")

    engine.dispose()


def test_alembic_fresh_legacy_and_idempotent_upgrades(tmp_path):
    # 1. Fresh empty database initializes cleanly to Alembic head
    fresh_url = f"sqlite:///{tmp_path / 'fresh.db'}"
    assert run_schema_migrations(fresh_url) == "initialized_fresh"
    fresh_engine = create_engine(fresh_url)
    try:
        fresh_tables = set(inspect(fresh_engine).get_table_names())
        assert {"users", "documents", "chat_sessions", "chat_messages", "chat_citations", "alembic_version"} <= fresh_tables
    finally:
        fresh_engine.dispose()

    # Re-running on an Alembic-managed database is an idempotent no-op
    assert run_schema_migrations(fresh_url) == "upgraded_from_alembic"

    # 2. Legacy pre-Phase-8 database (existing users/docs/messages, no chat_citations, no alembic_version)
    legacy_url = f"sqlite:///{tmp_path / 'legacy_pre_citations.db'}"
    legacy_engine = create_engine(legacy_url)
    try:
        # Create only Phase 1-7 tables without chat_citations
        Base.metadata.create_all(
            bind=legacy_engine,
            tables=[
                Base.metadata.tables["users"],
                Base.metadata.tables["documents"],
                Base.metadata.tables["chat_sessions"],
                Base.metadata.tables["chat_messages"],
            ],
        )
        with legacy_engine.begin() as conn:
            conn.exec_driver_sql(
                "INSERT INTO users (id, username, email, password_hash) VALUES (1, 'legacy_u', 'legacy@example.com', 'hash')"
            )
            conn.exec_driver_sql(
                "INSERT INTO documents (id, filename, original_name, file_type, file_size, user_id) VALUES (1, '1_old.txt', 'old.txt', '.txt', 0.1, 1)"
            )
            conn.exec_driver_sql(
                "INSERT INTO chat_sessions (id, document_id) VALUES (1, 1)"
            )
            conn.exec_driver_sql(
                "INSERT INTO chat_messages (id, session_id, role, content) VALUES (1, 1, 'user', 'Hello legacy'), (2, 1, 'assistant', 'Legacy answer')"
            )
    finally:
        legacy_engine.dispose()

    assert run_schema_migrations(legacy_url) == "upgraded_legacy_pre_citations"

    verify_engine = create_engine(legacy_url)
    try:
        tables = set(inspect(verify_engine).get_table_names())
        assert {"chat_citations", "alembic_version"} <= tables
        with verify_engine.connect() as conn:
            msg_count = conn.exec_driver_sql("SELECT COUNT(*) FROM chat_messages").scalar()
            doc_count = conn.exec_driver_sql("SELECT COUNT(*) FROM documents").scalar()
            assert msg_count == 2
            assert doc_count == 1
    finally:
        verify_engine.dispose()

    # Second run stays safe and preserves existing rows
    assert run_schema_migrations(legacy_url) == "upgraded_from_alembic"


def test_embedding_preload_startup_and_readiness_failure_handling(tmp_path, monkeypatch):
    chroma_dir = tmp_path / "preload_chroma"
    chroma_dir.mkdir()
    isolated_chroma = chromadb.PersistentClient(path=str(chroma_dir))
    monkeypatch.setattr(vector_store_module, "chroma_client", isolated_chroma)

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    PreloadSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def _build_app():
        settings = APISettings(
            app_env="development",
            jwt_secret_key=TEST_JWT_SECRET,
            preload_embeddings=True,
            _env_file=None,
        )
        application = create_app(settings=settings)

        def override_get_db():
            db = PreloadSessionLocal()
            try:
                yield db
            finally:
                db.close()

        application.dependency_overrides[get_db] = override_get_db
        return application

    embeddings_module.clear_embeddings_cache()
    try:
        # 1. Successful startup preload sets loaded status and reports ready
        monkeypatch.setattr(embeddings_module, "HuggingFaceEmbeddings", lambda **_kw: _DeterministicEmbeddings())
        app_ok = _build_app()
        with TestClient(app_ok) as client:
            res = client.get("/api/health/ready")
            assert res.status_code == 200
            body = res.json()
            assert body["status"] == "ready"
            assert body["checks"]["embeddings"]["status"] == "ok"
            assert embeddings_module.get_embeddings_status()["loaded"] is True

        # 2. Failed preload reports 503 unavailable cleanly without leaking secrets/exceptions
        embeddings_module.clear_embeddings_cache()

        def _broken_hf(**_kw):
            raise RuntimeError("secret-internal-hf-error-details")

        monkeypatch.setattr(embeddings_module, "HuggingFaceEmbeddings", _broken_hf)
        app_fail = _build_app()
        with TestClient(app_fail) as client:
            res_fail = client.get("/api/health/ready")
            assert res_fail.status_code == 503
            body_fail = res_fail.json()
            assert body_fail["status"] == "not_ready"
            assert body_fail["checks"]["embeddings"]["status"] == "unavailable"
            assert "secret-internal-hf-error-details" not in res_fail.text
    finally:
        embeddings_module.clear_embeddings_cache()
        engine.dispose()


def test_docker_workflow_embedded_and_dynamic_python_compile():
    import ast
    from pathlib import Path
    import re
    import textwrap
    import yaml

    workflow_path = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "docker-verify.yml"
    workflow_raw = workflow_path.read_text(encoding="utf-8")
    workflow_data = yaml.safe_load(workflow_raw)
    steps = workflow_data["jobs"]["docker-compose-verify"]["steps"]

    py_blocks = []
    for step in steps:
        run_script = step.get("run", "")
        for match in re.finditer(r"python3? - <<'PY'\n(.*?)\n[ \t]*PY", run_script, re.S):
            py_blocks.append(textwrap.dedent(match.group(1)))

    assert len(py_blocks) == 6

    sample_ctx = {
        "textwrap": textwrap,
        "users": {"a": {"id": 101}, "b": {"id": 102}},
        "doc_a_id": 11,
        "doc_b_id": 12,
        "snap_a": {"file_path": "/app/data/uploads/101_sample.txt", "chunk_ids": ["doc_11_chunk_0"]},
        "state": {"users": {"a": {"id": 101}, "b": {"id": 102}}},
    }
    target_vars = {"inspect_code", "verify_persisted", "verify_deleted_a_b_intact", "snapshot_code"}
    compiled_dynamic: dict[str, str] = {}

    for idx, block in enumerate(py_blocks):
        tree = ast.parse(block, filename=f"<workflow_block_{idx}>")
        compile(tree, filename=f"<workflow_block_{idx}>", mode="exec")
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                var_name = node.targets[0].id
                if var_name in target_vars:
                    expr = ast.Expression(body=node.value)
                    ast.fix_missing_locations(expr)
                    generated_src = eval(compile(expr, f"<expr_{var_name}>", "eval"), dict(sample_ctx))
                    compile(generated_src, f"<dynamic_{var_name}>", "exec")
                    compiled_dynamic[var_name] = generated_src

    assert set(compiled_dynamic.keys()) == target_vars

