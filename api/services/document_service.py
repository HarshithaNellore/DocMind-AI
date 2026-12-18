import io
import os
from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session
from auth.models import Document
from config.settings import MAX_FILE_SIZE_MB, UPLOAD_DIR
from document_processing.processor import DocumentProcessor
from rag.vector_store import delete_document
from api.schemas.documents import (
    DocumentDeleteResponse,
    DocumentLibrarySummary,
    DocumentListResponse,
    DocumentResponse,
    DocumentUploadResponse,
)
from utils.logger import get_logger

logger = get_logger(__name__)

_READ_CHUNK_BYTES = 64 * 1024


class _UploadedFileAdapter(io.BytesIO):
    """Adapts bounded uploaded bytes to the interface expected by DocumentProcessor."""

    def __init__(self, name: str, data: bytes):
        super().__init__(data)
        self.name = name


def _read_bounded_upload(upload_file: UploadFile) -> tuple[str, bytes]:
    """Read an UploadFile in chunks while enforcing MAX_FILE_SIZE_MB incrementally."""
    raw_name = (upload_file.filename or "").replace("\\", "/")
    original_name = os.path.basename(raw_name).strip()
    if not original_name or len(original_name) > 255:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The file name is invalid or too long.",
        )

    max_bytes = MAX_FILE_SIZE_MB * 1024 * 1024
    buffer = bytearray()
    upload_file.file.seek(0)

    while True:
        chunk = upload_file.file.read(_READ_CHUNK_BYTES)
        if not chunk:
            break
        if len(buffer) + len(chunk) > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"Files must be {MAX_FILE_SIZE_MB} MB or smaller.",
            )
        buffer.extend(chunk)

    return original_name, bytes(buffer)


def upload_user_document(
    user_id: int,
    upload_file: UploadFile,
    db: Session,
) -> DocumentUploadResponse:
    """Validate, process, embed, and persist an uploaded document for the authenticated user."""
    original_name, content = _read_bounded_upload(upload_file)
    adapter = _UploadedFileAdapter(original_name, content)
    processor = DocumentProcessor(user_id)

    try:
        db_doc = processor.process_file(adapter, db=db)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Document upload processing failed for user %s", user_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The document could not be processed. Please try again.",
        ) from exc

    return DocumentUploadResponse(
        document=DocumentResponse.model_validate(db_doc),
        processing_status="processed",
        message="Document processed and indexed successfully.",
    )


def list_user_documents(
    user_id: int,
    db: Session,
    page: int = 1,
    page_size: int = 20,
) -> DocumentListResponse:
    """Return paginated documents and summary metrics owned strictly by the authenticated user."""
    base_query = db.query(Document).filter(Document.user_id == user_id)
    total = base_query.count()
    total_pages = (total + page_size - 1) // page_size if total > 0 else 0

    rows = (
        base_query.order_by(Document.upload_date.desc(), Document.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    storage_raw = (
        db.query(func.coalesce(func.sum(Document.file_size), 0.0))
        .filter(Document.user_id == user_id)
        .scalar()
    )
    total_storage_mb = round(float(storage_raw or 0.0), 2)

    if total == 0:
        total_pdf_pages: int | None = 0
    else:
        pdf_page_count, pdf_page_sum = (
            db.query(
                func.count(Document.page_count),
                func.coalesce(func.sum(Document.page_count), 0),
            )
            .filter(Document.user_id == user_id)
            .one()
        )
        total_pdf_pages = int(pdf_page_sum) if pdf_page_count > 0 else None

    return DocumentListResponse(
        items=[DocumentResponse.model_validate(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        summary=DocumentLibrarySummary(
            total_documents=total,
            total_pdf_pages=total_pdf_pages,
            total_storage_mb=total_storage_mb,
        ),
    )


def get_user_document(
    user_id: int,
    document_id: int,
    db: Session,
) -> DocumentResponse:
    """Fetch a single document owned by the authenticated user, or raise 404."""
    doc = (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == user_id)
        .first()
    )
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )
    return DocumentResponse.model_validate(doc)


def delete_user_document(
    user_id: int,
    document_id: int,
    db: Session,
) -> DocumentDeleteResponse:
    """Delete a single document's vectors, MySQL record, and stored file after ownership check."""
    owned_doc = (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == user_id)
        .first()
    )
    if owned_doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    safe_stored_name = os.path.basename(owned_doc.filename)

    try:
        delete_document(user_id, safe_stored_name, document_id=owned_doc.id)
    except Exception as exc:
        logger.exception(
            "Failed to delete vector chunks for document %s (user %s)",
            document_id,
            user_id,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not remove document embeddings. Please try again.",
        ) from exc

    try:
        db.delete(owned_doc)
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.exception(
            "Failed to delete database record for document %s (user %s)",
            document_id,
            user_id,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete document record. Please try again.",
        ) from exc

    file_path = os.path.join(UPLOAD_DIR, safe_stored_name)
    if os.path.exists(file_path):
        try:
            os.remove(file_path)
        except OSError:
            logger.warning(
                "Document %s deleted from DB and vectors, but stored file cleanup failed.",
                document_id,
                exc_info=True,
            )

    return DocumentDeleteResponse(
        id=document_id,
        message="Document deleted successfully.",
    )
