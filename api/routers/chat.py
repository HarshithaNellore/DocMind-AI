from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from api.core.config import APISettings, get_api_settings
from api.core.rate_limit import rate_limit_dependency
from api.dependencies.auth import get_current_user
from api.dependencies.database import get_db
from api.schemas.chat import (
    ChatDocumentItem,
    ChatHistoryDeleteResponse,
    ChatHistoryResponse,
    ChatMessageRequest,
    ChatSessionListResponse,
    ChatTurnResponse,
)
from api.services.chat_service import (
    clear_document_chat_history,
    get_document_chat_history,
    list_chat_eligible_documents,
    list_user_chat_sessions,
    send_document_chat_message,
    summarize_document_chat,
)
from auth.models import User

router = APIRouter(prefix="/chat", tags=["Chat & RAG"])


@router.get(
    "/documents",
    response_model=list[ChatDocumentItem],
    summary="List documents eligible for chat",
)
def get_chat_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ChatDocumentItem]:
    """Return all uploaded documents belonging to the authenticated user."""
    return list_chat_eligible_documents(current_user.id, db)


@router.get(
    "/history",
    response_model=ChatSessionListResponse,
    summary="List authenticated user's chat sessions",
)
def list_chat_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatSessionListResponse:
    """Return paginated conversation sessions for the authenticated user."""
    return list_user_chat_sessions(current_user.id, db, page=page, page_size=page_size)


@router.get(
    "/{document_id}/history",
    response_model=ChatHistoryResponse,
    summary="Get conversation history for a document",
)
def get_chat_history_for_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatHistoryResponse:
    """Return chronological chat messages for the specified owned document."""
    return get_document_chat_history(current_user.id, document_id, db)


@router.post(
    "/{document_id}/messages",
    response_model=ChatTurnResponse,
    summary="Ask a question about a specific document",
)
def post_chat_message(
    document_id: int,
    payload: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: APISettings = Depends(get_api_settings),
    _rate_limit: None = Depends(rate_limit_dependency("chat_message", "rate_limit_chat_per_minute")),
) -> ChatTurnResponse:
    """Run conversational RAG restricted to the selected document and persist the turn."""
    return send_document_chat_message(
        current_user.id,
        document_id,
        payload.message,
        db,
        settings=settings,
    )


@router.post(
    "/{document_id}/summarize",
    response_model=ChatTurnResponse,
    summary="Summarize the selected document",
)
def post_document_summary(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: APISettings = Depends(get_api_settings),
    _rate_limit: None = Depends(rate_limit_dependency("chat_summarize", "rate_limit_chat_per_minute")),
) -> ChatTurnResponse:
    """Generate a summary grounded in the selected document and persist the turn."""
    return summarize_document_chat(
        current_user.id,
        document_id,
        db,
        settings=settings,
    )


@router.delete(
    "/{document_id}/history",
    response_model=ChatHistoryDeleteResponse,
    summary="Clear conversation history for a document",
)
def delete_chat_history_for_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatHistoryDeleteResponse:
    """Delete conversation messages for an owned document without deleting the document."""
    return clear_document_chat_history(current_user.id, document_id, db)
