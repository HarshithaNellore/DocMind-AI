from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session
from api.core.rate_limit import rate_limit_dependency
from api.dependencies.auth import get_current_user
from api.dependencies.database import get_db
from api.schemas.documents import (
    DocumentDeleteResponse,
    DocumentListResponse,
    DocumentResponse,
    DocumentUploadResponse,
)
from api.services.document_service import (
    delete_user_document,
    get_user_document,
    list_user_documents,
    upload_user_document,
)
from auth.models import User

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and index a document",
)
def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _rate_limit: None = Depends(rate_limit_dependency("doc_upload", "rate_limit_upload_per_minute")),
) -> DocumentUploadResponse:
    """Validate, chunk, embed, and persist a PDF, DOCX, or TXT file for the authenticated user."""
    return upload_user_document(current_user.id, file, db)


@router.get(
    "",
    response_model=DocumentListResponse,
    summary="List authenticated user's documents",
)
def list_documents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    """Return paginated documents belonging strictly to the authenticated user."""
    return list_user_documents(current_user.id, db, page=page, page_size=page_size)


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    summary="Get document details",
)
def get_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    """Return details for a single document owned by the authenticated user."""
    return get_user_document(current_user.id, document_id, db)


@router.delete(
    "/{document_id}",
    response_model=DocumentDeleteResponse,
    summary="Delete a document and its vector chunks",
)
def delete_document_endpoint(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentDeleteResponse:
    """Remove the document's ChromaDB chunks, MySQL record, and stored file."""
    return delete_user_document(current_user.id, document_id, db)
