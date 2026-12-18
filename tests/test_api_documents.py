import io
import os
import chromadb
from docx import Document as DocxBuilder
from fastapi.testclient import TestClient
import pymupdf
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from api.core.config import APISettings
from api.dependencies.database import get_db
from api.main import create_app
from auth.models import Base, Document as DBDocument
from document_processing import processor as processor_module
from rag import vector_store as vector_store_module

TEST_JWT_SECRET = "test-only-super-strong-jwt-secret-key-with-at-least-32-chars"


class _FakeEmbeddings:
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[float((i % 5) + 1) * 0.1, 0.2, 0.3, 0.4] for i, _ in enumerate(texts)]

    def embed_query(self, text: str) -> list[float]:
        return [0.1, 0.2, 0.3, 0.4]


def _build_pdf_bytes(text: str = "DocMind PDF test content.") -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    if text:
        page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def _build_docx_bytes(text: str = "DocMind DOCX test content.") -> bytes:
    doc = DocxBuilder()
    if text:
        doc.add_paragraph(text)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


@pytest.fixture
def docs_test_env(tmp_path, monkeypatch):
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
        yield client, TestingSessionLocal, isolated_chroma, upload_dir


def _register_and_headers(client: TestClient, username: str, email: str) -> tuple[int, dict[str, str]]:
    res = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "email": email,
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201
    payload = res.json()
    return payload["user"]["id"], {"Authorization": f"Bearer {payload['access_token']}"}


def test_unauthenticated_document_requests_return_401(docs_test_env):
    client, *_ = docs_test_env
    assert client.get("/api/documents").status_code == 401
    assert client.get("/api/documents/1").status_code == 401
    assert client.delete("/api/documents/1").status_code == 401
    assert (
        client.post(
            "/api/documents/upload",
            files={"file": ("notes.txt", b"hello", "text/plain")},
        ).status_code
        == 401
    )


def test_upload_pdf_docx_txt_and_list_with_summary(docs_test_env):
    client, _session_factory, isolated_chroma, upload_dir = docs_test_env
    user_id, headers = _register_and_headers(client, "alice", "alice@example.com")

    # Empty list initially
    empty_res = client.get("/api/documents", headers=headers)
    assert empty_res.status_code == 200
    assert empty_res.json()["items"] == []
    assert empty_res.json()["total"] == 0
    assert empty_res.json()["summary"]["total_pdf_pages"] == 0

    # Upload TXT, DOCX, PDF
    txt_res = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("notes.txt", b"DocMind plain text knowledge.", "text/plain")},
    )
    docx_res = client.post(
        "/api/documents/upload",
        headers=headers,
        files={
            "file": (
                "spec.docx",
                _build_docx_bytes("DocMind DOCX specification."),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    pdf_res = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("guide.pdf", _build_pdf_bytes("DocMind PDF guide."), "application/pdf")},
    )

    assert txt_res.status_code == 201
    assert docx_res.status_code == 201
    assert pdf_res.status_code == 201

    pdf_doc = pdf_res.json()["document"]
    assert pdf_doc["original_name"] == "guide.pdf"
    assert pdf_doc["file_type"] == "pdf"
    assert pdf_doc["page_count"] == 1
    assert pdf_doc["processing_status"] == "processed"

    # Verify vectors stored in user's isolated Chroma collection
    collection = isolated_chroma.get_collection(f"user_{user_id}_collection")
    assert collection.count() >= 3

    # Verify stored files do not leak internal path in API response
    assert str(upload_dir) not in pdf_res.text

    # List & summary
    list_res = client.get("/api/documents?page=1&page_size=2", headers=headers)
    assert list_res.status_code == 200
    data = list_res.json()
    assert data["total"] == 3
    assert data["page"] == 1
    assert data["page_size"] == 2
    assert data["total_pages"] == 2
    assert len(data["items"]) == 2
    assert data["summary"]["total_documents"] == 3
    assert data["summary"]["total_pdf_pages"] == 1

    page2_res = client.get("/api/documents?page=2&page_size=2", headers=headers)
    assert page2_res.status_code == 200
    assert len(page2_res.json()["items"]) == 1


def test_upload_validation_errors(docs_test_env, monkeypatch):
    client, *_ = docs_test_env
    _user_id, headers = _register_and_headers(client, "bob", "bob@example.com")

    # Unsupported extension
    bad_ext = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400
    assert "not supported" in bad_ext.json()["detail"].lower()

    # Spoofed PDF
    fake_pdf = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("fake.pdf", b"not actually a pdf", "application/pdf")},
    )
    assert fake_pdf.status_code == 400
    assert "valid pdf" in fake_pdf.json()["detail"].lower()

    # Corrupted DOCX
    fake_docx = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("fake.docx", b"not a zip archive", "application/octet-stream")},
    )
    assert fake_docx.status_code == 400

    # Invalid UTF-8 TXT
    bad_txt = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("binary.txt", b"\xff\xfe\x00\x80", "text/plain")},
    )
    assert bad_txt.status_code == 400

    # Empty extracted content (whitespace-only TXT and blank PDF)
    empty_txt = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("blank.txt", b"   \n\t  ", "text/plain")},
    )
    assert empty_txt.status_code == 400

    blank_pdf = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("blank.pdf", _build_pdf_bytes(""), "application/pdf")},
    )
    assert blank_pdf.status_code == 400

    # Oversized upload enforced while streaming
    monkeypatch.setattr("api.services.document_service.MAX_FILE_SIZE_MB", 1)
    oversized = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("huge.txt", b"a" * (1024 * 1024 + 10), "text/plain")},
    )
    assert oversized.status_code == 413


def test_user_isolation_and_single_document_vector_deletion(docs_test_env):
    client, SessionLocal, isolated_chroma, upload_dir = docs_test_env
    user1_id, headers1 = _register_and_headers(client, "user_one", "one@example.com")
    _user2_id, headers2 = _register_and_headers(client, "user_two", "two@example.com")

    doc_a = client.post(
        "/api/documents/upload",
        headers=headers1,
        files={"file": ("doc_a.txt", b"Alpha content for user one.", "text/plain")},
    ).json()["document"]
    doc_b = client.post(
        "/api/documents/upload",
        headers=headers1,
        files={"file": ("doc_b.txt", b"Beta content for user one.", "text/plain")},
    ).json()["document"]

    # Cross-user listing, detail, and delete must be isolated
    user2_list = client.get("/api/documents", headers=headers2)
    assert user2_list.status_code == 200
    assert user2_list.json()["total"] == 0

    assert client.get(f"/api/documents/{doc_a['id']}", headers=headers2).status_code == 404
    assert client.delete(f"/api/documents/{doc_a['id']}", headers=headers2).status_code == 404

    # Owner can view details
    detail = client.get(f"/api/documents/{doc_a['id']}", headers=headers1)
    assert detail.status_code == 200
    assert detail.json()["original_name"] == "doc_a.txt"

    # Capture stored internal filenames before deleting doc_a
    with SessionLocal() as db:
        row_a = db.query(DBDocument).filter(DBDocument.id == doc_a["id"]).first()
        row_b = db.query(DBDocument).filter(DBDocument.id == doc_b["id"]).first()
        stored_a = row_a.filename
        stored_b = row_b.filename

    # Delete doc_a only
    del_res = client.delete(f"/api/documents/{doc_a['id']}", headers=headers1)
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] is True

    # Verify doc_a gone and doc_b intact in MySQL, filesystem, and ChromaDB
    assert client.get(f"/api/documents/{doc_a['id']}", headers=headers1).status_code == 404
    assert client.get(f"/api/documents/{doc_b['id']}", headers=headers1).status_code == 200
    assert not os.path.exists(upload_dir / stored_a)
    assert os.path.exists(upload_dir / stored_b)

    collection = isolated_chroma.get_collection(f"user_{user1_id}_collection")
    remaining_a = collection.get(where={"source": stored_a})
    remaining_b = collection.get(where={"source": stored_b})
    assert len(remaining_a["ids"]) == 0
    assert len(remaining_b["ids"]) >= 1


def test_vector_store_and_database_failure_handling(docs_test_env, monkeypatch):
    client, SessionLocal, _isolated_chroma, upload_dir = docs_test_env
    _user_id, headers = _register_and_headers(client, "resilient", "resilient@example.com")

    # 1. Vector store failure during upload must not leave DB record or uploaded file
    monkeypatch.setattr(
        processor_module,
        "add_documents",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("ChromaDB unavailable")),
    )
    failed_upload = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("fail.txt", b"Should roll back cleanly.", "text/plain")},
    )
    assert failed_upload.status_code == 500
    assert "ChromaDB unavailable" not in failed_upload.text
    assert list(upload_dir.iterdir()) == []
    with SessionLocal() as db:
        assert db.query(DBDocument).count() == 0

    # Restore working add_documents and upload a document
    monkeypatch.setattr(processor_module, "add_documents", vector_store_module.add_documents)
    ok_upload = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("ok.txt", b"Persisted content.", "text/plain")},
    )
    assert ok_upload.status_code == 201
    doc_id = ok_upload.json()["document"]["id"]

    # 2. Vector store failure during deletion must preserve DB row
    monkeypatch.setattr(
        "api.services.document_service.delete_document",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("Chroma delete failed")),
    )
    failed_del = client.delete(f"/api/documents/{doc_id}", headers=headers)
    assert failed_del.status_code == 500
    assert "Chroma delete failed" not in failed_del.text
    assert client.get(f"/api/documents/{doc_id}", headers=headers).status_code == 200
