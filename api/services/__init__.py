"""Business-logic service integration layer."""

from api.services.auth_service import authenticate_account, register_account
from api.services.chat_service import (
    clear_document_chat_history,
    get_document_chat_history,
    list_chat_eligible_documents,
    list_user_chat_sessions,
    send_document_chat_message,
    summarize_document_chat,
)
from api.services.document_service import (
    delete_user_document,
    get_user_document,
    list_user_documents,
    upload_user_document,
)
from api.services.health_service import check_database_readiness, get_liveness_status, get_readiness_status

__all__ = [
    "authenticate_account",
    "check_database_readiness",
    "clear_document_chat_history",
    "delete_user_document",
    "get_document_chat_history",
    "get_liveness_status",
    "get_readiness_status",
    "get_user_document",
    "list_chat_eligible_documents",
    "list_user_chat_sessions",
    "list_user_documents",
    "register_account",
    "send_document_chat_message",
    "summarize_document_chat",
    "upload_user_document",
]
