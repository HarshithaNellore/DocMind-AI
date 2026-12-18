import chromadb
from fastapi.testclient import TestClient
from langchain_core.documents import Document as LCDocument
import pymupdf
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from api.core.config import APISettings
from api.dependencies.database import get_db
from api.main import create_app
from auth.models import Base, ChatMessage, Document as DBDocument
from document_processing import processor as processor_module
from rag import vector_store as vector_store_module

TEST_JWT_SECRET = "test-only-super-strong-jwt-secret-key-with-at-least-32-chars"


class _FakeEmbeddings:
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            lower = text.lower()
            if "mars" in lower or "olympus" in lower:
                vectors.append([1.0, 0.0, 0.0, 0.0])
            elif "venus" in lower or "cloud" in lower:
                vectors.append([0.0, 1.0, 0.0, 0.0])
            else:
                vectors.append([0.0, 0.0, 1.0, 0.0])
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


def _build_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture
def chat_test_env(tmp_path, monkeypatch):
    upload_dir = tmp_path / "uploads"
    chroma_dir = tmp_path / "chroma"
    upload_dir.mkdir()
    chroma_dir.mkdir()

    monkeypatch.setattr(processor_module, "UPLOAD_DIR", str(upload_dir))
    monkeypatch.setattr("api.services.document_service.UPLOAD_DIR", str(upload_dir))

    isolated_chroma = chromadb.PersistentClient(path=str(chroma_dir))
    monkeypatch.setattr(vector_store_module, "chroma_client", isolated_chroma)
    monkeypatch.setattr(vector_store_module, "get_embeddings", lambda: _FakeEmbeddings())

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
        yield client, TestingSessionLocal, isolated_chroma


def _register_and_headers(client: TestClient, username: str, email: str) -> tuple[int, dict[str, str]]:
    res = client.post(
        "/api/auth/register",
        json={"username": username, "email": email, "password": "StrongPassword123!"},
    )
    assert res.status_code == 201
    payload = res.json()
    return payload["user"]["id"], {"Authorization": f"Bearer {payload['access_token']}"}


def test_unauthenticated_and_invalid_jwt_rejected_for_chat(chat_test_env):
    client, *_ = chat_test_env
    bad_headers = {"Authorization": "Bearer invalid.jwt.token"}

    for headers in ({}, bad_headers):
        assert client.get("/api/chat/documents", headers=headers).status_code == 401
        assert client.get("/api/chat/history", headers=headers).status_code == 401
        assert client.get("/api/chat/1/history", headers=headers).status_code == 401
        assert (
            client.post("/api/chat/1/messages", headers=headers, json={"message": "hi"}).status_code
            == 401
        )
        assert client.post("/api/chat/1/summarize", headers=headers).status_code == 401
        assert client.delete("/api/chat/1/history", headers=headers).status_code == 401


def test_document_restricted_retrieval_citations_and_multiturn_persistence(chat_test_env, monkeypatch):
    client, SessionLocal, _chroma = chat_test_env
    _user_id, headers = _register_and_headers(client, "alice_chat", "alice_chat@example.com")

    # Upload a PDF (has page metadata) and a TXT (must NOT fabricate page numbers)
    pdf_up = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("mars_report.pdf", _build_pdf_bytes("Mars has Olympus Mons, the tallest volcano."), "application/pdf")},
    )
    txt_up = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("venus_notes.txt", b"Venus has dense sulfuric acid clouds.", "text/plain")},
    )
    assert pdf_up.status_code == 201
    assert txt_up.status_code == 201
    pdf_id = pdf_up.json()["document"]["id"]
    txt_id = txt_up.json()["document"]["id"]

    chat_docs = client.get("/api/chat/documents", headers=headers)
    assert chat_docs.status_code == 200
    assert len(chat_docs.json()) == 2

    captured_calls = []

    def fake_rag_chain_factory(retriever):
        class _FakeRagChain:
            def invoke(self, inputs):
                # Exercise the real ChromaDB retriever restricted to the target document!
                retrieved = retriever.invoke(inputs["input"])
                captured_calls.append(
                    {
                        "input": inputs["input"],
                        "chat_history": list(inputs["chat_history"]),
                        "retrieved_sources": [d.metadata.get("source") for d in retrieved],
                    }
                )
                return {
                    "context": retrieved,
                    "answer": f"Grounded answer for: {inputs['input']}",
                }

        return _FakeRagChain()

    monkeypatch.setattr("api.services.chat_service.get_conversational_rag_chain", fake_rag_chain_factory)

    # Turn 1 on mars_report.pdf
    turn1 = client.post(
        f"/api/chat/{pdf_id}/messages",
        headers=headers,
        json={"message": "What is on Mars?"},
    )
    assert turn1.status_code == 200
    t1_data = turn1.json()
    assert t1_data["document_id"] == pdf_id
    assert t1_data["document_name"] == "mars_report.pdf"
    assert len(t1_data["sources"]) >= 1
    assert t1_data["sources"][0]["document_name"] == "mars_report.pdf"
    assert t1_data["sources"][0]["page"] == 1
    assert "Olympus Mons" in t1_data["sources"][0]["excerpt"]

    # Turn 2 checks multi-turn history forwarding and strict source isolation
    turn2 = client.post(
        f"/api/chat/{pdf_id}/messages",
        headers=headers,
        json={"message": "How tall is it?"},
    )
    assert turn2.status_code == 200
    assert len(captured_calls[1]["chat_history"]) == 2
    assert captured_calls[1]["chat_history"][0].content == "What is on Mars?"
    assert captured_calls[1]["chat_history"][1].content == "Grounded answer for: What is on Mars?"

    with SessionLocal() as db:
        pdf_stored_name = db.query(DBDocument).filter(DBDocument.id == pdf_id).first().filename
        txt_stored_name = db.query(DBDocument).filter(DBDocument.id == txt_id).first().filename
    assert all(src == pdf_stored_name for src in captured_calls[0]["retrieved_sources"])
    assert txt_stored_name not in captured_calls[0]["retrieved_sources"]

    # TXT document must omit page numbers (page is None, never fabricated)
    txt_turn = client.post(
        f"/api/chat/{txt_id}/messages",
        headers=headers,
        json={"message": "What clouds are on Venus?"},
    )
    assert txt_turn.status_code == 200
    assert txt_turn.json()["sources"][0]["document_name"] == "venus_notes.txt"
    assert txt_turn.json()["sources"][0]["page"] is None

    # History endpoints
    doc_hist = client.get(f"/api/chat/{pdf_id}/history", headers=headers)
    assert doc_hist.status_code == 200
    assert len(doc_hist.json()["messages"]) == 4
    assert [m["role"] for m in doc_hist.json()["messages"]] == [
        "user",
        "assistant",
        "user",
        "assistant",
    ]

    sessions = client.get("/api/chat/history?page=1&page_size=10", headers=headers)
    assert sessions.status_code == 200
    assert sessions.json()["total"] == 2
    counts = {item["document_id"]: item["message_count"] for item in sessions.json()["items"]}
    assert counts[pdf_id] == 4
    assert counts[txt_id] == 2


def test_cross_user_isolation_and_delete_history_preserves_document(chat_test_env, monkeypatch):
    client, SessionLocal, _chroma = chat_test_env
    _u1_id, h1 = _register_and_headers(client, "owner_user", "owner@example.com")
    _u2_id, h2 = _register_and_headers(client, "other_user", "other@example.com")

    up = client.post(
        "/api/documents/upload",
        headers=h1,
        files={"file": ("secret.txt", b"Confidential owner content.", "text/plain")},
    )
    doc_id = up.json()["document"]["id"]

    def fake_rag_chain_factory(retriever):
        class _FakeRagChain:
            def invoke(self, inputs):
                return {"context": retriever.invoke(inputs["input"]), "answer": "Owner answer."}

        return _FakeRagChain()

    monkeypatch.setattr("api.services.chat_service.get_conversational_rag_chain", fake_rag_chain_factory)
    assert client.post(f"/api/chat/{doc_id}/messages", headers=h1, json={"message": "Summarize"}).status_code == 200

    # User 2 cannot access User 1's document or conversation
    assert client.get("/api/chat/documents", headers=h2).json() == []
    assert client.get("/api/chat/history", headers=h2).json()["total"] == 0
    assert client.get(f"/api/chat/{doc_id}/history", headers=h2).status_code == 404
    assert client.post(f"/api/chat/{doc_id}/messages", headers=h2, json={"message": "Steal"}).status_code == 404
    assert client.post(f"/api/chat/{doc_id}/summarize", headers=h2).status_code == 404
    assert client.delete(f"/api/chat/{doc_id}/history", headers=h2).status_code == 404

    # Owner clears history without deleting the document
    cleared = client.delete(f"/api/chat/{doc_id}/history", headers=h1)
    assert cleared.status_code == 200
    assert cleared.json()["cleared"] is True
    assert client.get(f"/api/chat/{doc_id}/history", headers=h1).json()["messages"] == []
    assert client.get(f"/api/documents/{doc_id}", headers=h1).status_code == 200
    with SessionLocal() as db:
        assert db.query(ChatMessage).count() == 0
        assert db.query(DBDocument).filter(DBDocument.id == doc_id).count() == 1


def test_empty_retrieval_and_upstream_failures(chat_test_env, monkeypatch):
    client, SessionLocal, _chroma = chat_test_env
    _u1_id, h1 = _register_and_headers(client, "resilient_chat", "resilient_chat@example.com")

    up = client.post(
        "/api/documents/upload",
        headers=h1,
        files={"file": ("notes.txt", b"Some factual notes.", "text/plain")},
    )
    doc_id = up.json()["document"]["id"]

    # Invalid / empty / oversized messages
    assert client.post(f"/api/chat/{doc_id}/messages", headers=h1, json={"message": "   "}).status_code == 422
    assert client.post(f"/api/chat/{doc_id}/messages", headers=h1, json={"message": "x" * 4001}).status_code == 422

    # 1. Empty retrieval result communicates insufficient supporting info
    class _EmptyContextChain:
        def invoke(self, _inputs):
            return {"context": [], "answer": "Should not be returned as supported fact."}

    monkeypatch.setattr("api.services.chat_service.get_conversational_rag_chain", lambda _r: _EmptyContextChain())
    empty_res = client.post(f"/api/chat/{doc_id}/messages", headers=h1, json={"message": "Unrelated topic?"})
    assert empty_res.status_code == 200
    assert "does not contain sufficient supporting information" in empty_res.json()["answer"]
    assert empty_res.json()["sources"] == []

    # 2. Gemini API failure returns 503 without saving dangling messages
    class _FailingChain:
        def invoke(self, _inputs):
            raise RuntimeError("Gemini quota exhausted with secret key AIzaSyFake")

    monkeypatch.setattr("api.services.chat_service.get_conversational_rag_chain", lambda _r: _FailingChain())
    before_count = SessionLocal().query(ChatMessage).count()
    gem_fail = client.post(f"/api/chat/{doc_id}/messages", headers=h1, json={"message": "Trigger failure"})
    assert gem_fail.status_code == 503
    assert "AIzaSyFake" not in gem_fail.text
    assert SessionLocal().query(ChatMessage).count() == before_count

    # 3. ChromaDB / retriever failure returns 503 without saving dangling messages
    monkeypatch.setattr(
        "api.services.chat_service.get_retriever",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("ChromaDB connection lost")),
    )
    chroma_fail = client.post(f"/api/chat/{doc_id}/messages", headers=h1, json={"message": "Trigger chroma fail"})
    assert chroma_fail.status_code == 503
    assert "ChromaDB connection lost" not in chroma_fail.text
    assert SessionLocal().query(ChatMessage).count() == before_count


def test_summarize_endpoint_uses_summary_chain(chat_test_env, monkeypatch):
    client, _SessionLocal, _chroma = chat_test_env
    _u1_id, h1 = _register_and_headers(client, "summ_user", "summ@example.com")

    up = client.post(
        "/api/documents/upload",
        headers=h1,
        files={"file": ("brief.txt", b"Mars has Olympus Mons.", "text/plain")},
    )
    doc_id = up.json()["document"]["id"]

    class _FakeSummaryChain:
        def invoke(self, inputs):
            assert len(inputs["context"]) >= 1
            return "## Summary\n- Mars has Olympus Mons."

    monkeypatch.setattr("api.services.chat_service.get_summary_chain", lambda: _FakeSummaryChain())
    res = client.post(f"/api/chat/{doc_id}/summarize", headers=h1)
    assert res.status_code == 200
    assert "Olympus Mons" in res.json()["answer"]
    assert res.json()["sources"][0]["document_name"] == "brief.txt"
