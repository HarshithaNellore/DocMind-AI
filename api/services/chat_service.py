from datetime import datetime, timezone
import inspect
import time
from fastapi import HTTPException, status
from langchain_core.messages import AIMessage, HumanMessage
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_random_exponential

from api.core.config import APISettings, get_api_settings
from api.schemas.chat import (
    ChatDocumentItem,
    ChatHistoryDeleteResponse,
    ChatHistoryResponse,
    ChatMessageResponse,
    ChatSessionListResponse,
    ChatSessionSummary,
    ChatTurnResponse,
    SourceCitation,
)
from auth.models import ChatCitation, ChatMessage, ChatSession, Document
from rag.chain import get_conversational_rag_chain, get_summary_chain
from rag.retriever import get_retriever
from utils.helpers import truncate_text
from utils.logger import get_logger

logger = get_logger(__name__)

_HISTORY_WINDOW = 20
_EXCERPT_MAX_CHARS = 320


def _is_transient_llm_error(exc: BaseException) -> bool:
    """Retry only transient upstream timeouts/unavailable/rate-limit errors."""
    if isinstance(exc, (ValueError, TypeError, HTTPException)):
        return False
    if isinstance(exc, (TimeoutError, ConnectionError)):
        return True
    msg = str(exc).upper()
    transient_markers = (
        "503",
        "504",
        "429",
        "DEADLINE_EXCEEDED",
        "UNAVAILABLE",
        "RESOURCE_EXHAUSTED",
        "TIMED OUT",
        "TIMEOUT",
        "CONNECTION",
    )
    return any(marker in msg for marker in transient_markers)


def _invoke_with_transient_retry(fn, max_retries: int):
    attempts = 1 + max(0, max_retries)
    retrying = retry(
        reraise=True,
        stop=stop_after_attempt(attempts),
        wait=wait_random_exponential(multiplier=0.5, max=4.0),
        retry=retry_if_exception(_is_transient_llm_error),
    )
    return retrying(fn)()


def _call_rag_chain_factory(chain_factory, retriever, settings: APISettings):
    """Support both production kwargs (timeout, max_retries) and legacy 1-arg test mocks."""
    sig = inspect.signature(chain_factory)
    if "timeout" in sig.parameters and "max_retries" in sig.parameters:
        return chain_factory(
            retriever,
            timeout=settings.gemini_timeout_seconds,
            max_retries=0,
        )
    return chain_factory(retriever)


def _call_summary_chain_factory(chain_factory, settings: APISettings):
    sig = inspect.signature(chain_factory)
    if "timeout" in sig.parameters and "max_retries" in sig.parameters:
        return chain_factory(
            timeout=settings.gemini_timeout_seconds,
            max_retries=0,
        )
    return chain_factory()


def _get_owned_document(user_id: int, document_id: int, db: Session) -> Document:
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
    return doc


def _get_or_create_session(db: Session, document_id: int) -> ChatSession:
    session = db.query(ChatSession).filter(ChatSession.document_id == document_id).first()
    if session is None:
        session = ChatSession(document_id=document_id)
        db.add(session)
        try:
            db.commit()
            db.refresh(session)
        except IntegrityError:
            db.rollback()
            session = db.query(ChatSession).filter(ChatSession.document_id == document_id).first()
            if session is None:
                raise
    return session


def _load_recent_langchain_history(db: Session, session_id: int) -> list:
    recent = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
        .limit(_HISTORY_WINDOW)
        .all()
    )
    chronological = list(reversed(recent))
    lc_messages = []
    for msg in chronological:
        if msg.role == "user":
            lc_messages.append(HumanMessage(content=msg.content))
        else:
            lc_messages.append(AIMessage(content=msg.content))
    return lc_messages


def _chunk_matches_owned_doc(metadata: dict, owned_doc_id: int, owned_filename: str) -> bool:
    if "document_id" in metadata and metadata["document_id"] is not None:
        return metadata["document_id"] == owned_doc_id
    return metadata.get("source") == owned_filename


def _build_citations(
    retrieved_docs: list,
    owned_doc_id: int,
    owned_original_name: str,
    owned_filename: str,
) -> list[SourceCitation]:
    citations: list[SourceCitation] = []
    seen_keys: set[tuple[int, int | None, str | None]] = set()

    for chunk in retrieved_docs:
        metadata = getattr(chunk, "metadata", None) or {}
        if not _chunk_matches_owned_doc(metadata, owned_doc_id, owned_filename):
            continue

        raw_page = metadata.get("page")
        page = raw_page if isinstance(raw_page, int) and not isinstance(raw_page, bool) else None

        raw_chunk_idx = metadata.get("chunk_index")
        chunk_id = str(raw_chunk_idx) if raw_chunk_idx is not None else None

        dedupe_key = (owned_doc_id, page, chunk_id)
        if dedupe_key in seen_keys:
            continue
        seen_keys.add(dedupe_key)

        content = (getattr(chunk, "page_content", "") or "").strip()
        if not content:
            continue

        citations.append(
            SourceCitation(
                document_id=owned_doc_id,
                document_name=owned_original_name,
                page=page,
                excerpt=truncate_text(content, max_length=_EXCERPT_MAX_CHARS),
                chunk_id=chunk_id,
            )
        )

    return citations


def _persist_turn(
    db: Session,
    session_id: int,
    user_text: str,
    assistant_text: str,
    sources: list[SourceCitation],
    owned_doc_id: int,
) -> tuple[ChatMessage, ChatMessage]:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    user_msg = ChatMessage(
        session_id=session_id,
        role="user",
        content=user_text,
        created_at=now,
    )
    assistant_msg = ChatMessage(
        session_id=session_id,
        role="assistant",
        content=assistant_text,
        created_at=now,
    )
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if session is not None:
        session.updated_at = now
    db.add(user_msg)
    db.add(assistant_msg)

    try:
        db.flush()
        for src in sources:
            db.add(
                ChatCitation(
                    message_id=assistant_msg.id,
                    document_id=owned_doc_id,
                    document_name=src.document_name,
                    page=src.page,
                    chunk_id=src.chunk_id,
                    excerpt=src.excerpt,
                )
            )
        db.commit()
        db.refresh(user_msg)
        db.refresh(assistant_msg)
    except Exception as exc:
        db.rollback()
        logger.exception("Failed to persist chat turn for session %s", session_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save the conversation message. Please try again.",
        ) from exc

    return user_msg, assistant_msg


def list_chat_eligible_documents(user_id: int, db: Session) -> list[ChatDocumentItem]:
    """Return documents owned by the authenticated user ordered by latest upload."""
    docs = (
        db.query(Document)
        .filter(Document.user_id == user_id)
        .order_by(Document.upload_date.desc(), Document.id.desc())
        .all()
    )
    return [ChatDocumentItem.model_validate(doc) for doc in docs]


def send_document_chat_message(
    user_id: int,
    document_id: int,
    message: str,
    db: Session,
    settings: APISettings | None = None,
) -> ChatTurnResponse:
    """Run document-restricted conversational RAG without holding DB locks during LLM I/O."""
    resolved_settings = settings or get_api_settings()

    owned_doc = _get_owned_document(user_id, document_id, db)
    owned_doc_id = owned_doc.id
    owned_original_name = owned_doc.original_name
    owned_filename = owned_doc.filename

    existing_session = (
        db.query(ChatSession)
        .filter(ChatSession.document_id == owned_doc_id)
        .first()
    )
    existing_session_id = existing_session.id if existing_session is not None else None
    lc_history = (
        _load_recent_langchain_history(db, existing_session_id)
        if existing_session_id is not None
        else []
    )
    # Release any active read transaction/connection before slow upstream LLM calls.
    db.rollback()

    t_rag = time.perf_counter()
    try:
        retriever = get_retriever(user_id, owned_filename, document_id=owned_doc_id)
        rag_chain = _call_rag_chain_factory(
            get_conversational_rag_chain,
            retriever,
            resolved_settings,
        )
        response = _invoke_with_transient_retry(
            lambda: rag_chain.invoke({"input": message, "chat_history": lc_history}),
            max_retries=resolved_settings.gemini_max_retries,
        )
    except ValueError as exc:
        logger.warning("RAG configuration error for document_id=%s: %s", owned_doc_id, exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI response service is not configured.",
        ) from exc
    except Exception as exc:
        logger.exception("RAG generation failed for document_id=%s", owned_doc_id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not generate a response right now. Please try again.",
        ) from exc
    rag_ms = round((time.perf_counter() - t_rag) * 1000.0, 2)

    retrieved_docs = response.get("context") or []
    sources = _build_citations(retrieved_docs, owned_doc_id, owned_original_name, owned_filename)

    if not sources:
        answer = (
            f'"{owned_original_name}" does not contain sufficient supporting '
            "information to answer that question."
        )
    else:
        raw_answer = response.get("answer")
        answer = str(raw_answer).strip() if raw_answer else ""
        if not answer:
            answer = (
                f'"{owned_original_name}" did not yield a complete answer. '
                "Please rephrase your question."
            )

    try:
        session = (
            db.query(ChatSession).filter(ChatSession.id == existing_session_id).first()
            if existing_session_id is not None
            else _get_or_create_session(db, owned_doc_id)
        )
        if session is None:
            session = _get_or_create_session(db, owned_doc_id)
    except Exception as exc:
        db.rollback()
        logger.exception("Failed to create chat session for document_id=%s", owned_doc_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not initialize chat session. Please try again.",
        ) from exc

    user_msg, assistant_msg = _persist_turn(
        db,
        session.id,
        message,
        answer,
        sources,
        owned_doc_id,
    )
    logger.info(
        "Chat turn completed document_id=%s session_id=%s chunks=%s rag_ms=%.2f",
        owned_doc_id,
        session.id,
        len(sources),
        rag_ms,
    )

    return ChatTurnResponse(
        session_id=session.id,
        document_id=owned_doc_id,
        document_name=owned_original_name,
        answer=answer,
        sources=sources,
        user_message=ChatMessageResponse(
            id=user_msg.id,
            role=user_msg.role,
            content=user_msg.content,
            created_at=user_msg.created_at,
            sources=[],
        ),
        assistant_message=ChatMessageResponse(
            id=assistant_msg.id,
            role=assistant_msg.role,
            content=assistant_msg.content,
            created_at=assistant_msg.created_at,
            sources=sources,
        ),
    )


def summarize_document_chat(
    user_id: int,
    document_id: int,
    db: Session,
    settings: APISettings | None = None,
) -> ChatTurnResponse:
    """Summarize the selected document using existing summary chain and persist turn + citations."""
    resolved_settings = settings or get_api_settings()

    owned_doc = _get_owned_document(user_id, document_id, db)
    owned_doc_id = owned_doc.id
    owned_original_name = owned_doc.original_name
    owned_filename = owned_doc.filename
    db.rollback()

    t_start = time.perf_counter()
    try:
        retriever = get_retriever(user_id, owned_filename, document_id=owned_doc_id)
        docs = retriever.invoke("summarize the main points")
        sources = _build_citations(docs or [], owned_doc_id, owned_original_name, owned_filename)

        if not sources:
            answer = (
                f'No indexed content was found for "{owned_original_name}" '
                "to generate a summary."
            )
        else:
            summary_chain = _call_summary_chain_factory(get_summary_chain, resolved_settings)
            raw_summary = _invoke_with_transient_retry(
                lambda: summary_chain.invoke({"context": docs}),
                max_retries=resolved_settings.gemini_max_retries,
            )
            answer = str(raw_summary).strip()
    except ValueError as exc:
        logger.warning("Summary configuration error for document_id=%s: %s", owned_doc_id, exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI response service is not configured.",
        ) from exc
    except Exception as exc:
        logger.exception("Document summary failed for document_id=%s", owned_doc_id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not generate a document summary right now. Please try again.",
        ) from exc
    elapsed_ms = round((time.perf_counter() - t_start) * 1000.0, 2)

    try:
        session = _get_or_create_session(db, owned_doc_id)
    except Exception as exc:
        db.rollback()
        logger.exception("Failed to create chat session for document_id=%s", owned_doc_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not initialize chat session. Please try again.",
        ) from exc

    prompt_text = f"Summarize {owned_original_name}"
    user_msg, assistant_msg = _persist_turn(
        db,
        session.id,
        prompt_text,
        answer,
        sources,
        owned_doc_id,
    )
    logger.info(
        "Document summary completed document_id=%s session_id=%s chunks=%s rag_ms=%.2f",
        owned_doc_id,
        session.id,
        len(sources),
        elapsed_ms,
    )

    return ChatTurnResponse(
        session_id=session.id,
        document_id=owned_doc_id,
        document_name=owned_original_name,
        answer=answer,
        sources=sources,
        user_message=ChatMessageResponse(
            id=user_msg.id,
            role=user_msg.role,
            content=user_msg.content,
            created_at=user_msg.created_at,
            sources=[],
        ),
        assistant_message=ChatMessageResponse(
            id=assistant_msg.id,
            role=assistant_msg.role,
            content=assistant_msg.content,
            created_at=assistant_msg.created_at,
            sources=sources,
        ),
    )


def get_document_chat_history(
    user_id: int,
    document_id: int,
    db: Session,
) -> ChatHistoryResponse:
    """Return chronological chat messages and persisted citations for an owned document."""
    owned_doc = _get_owned_document(user_id, document_id, db)
    session = (
        db.query(ChatSession)
        .filter(ChatSession.document_id == owned_doc.id)
        .first()
    )
    if session is None:
        return ChatHistoryResponse(
            session_id=None,
            document_id=owned_doc.id,
            document_name=owned_doc.original_name,
            messages=[],
        )

    messages = (
        db.query(ChatMessage)
        .options(selectinload(ChatMessage.citations))
        .filter(ChatMessage.session_id == session.id)
        .order_by(ChatMessage.created_at.asc(), ChatMessage.id.asc())
        .all()
    )

    serialized_messages: list[ChatMessageResponse] = []
    for msg in messages:
        # Validate citation ownership against the owned document; legacy messages keep [].
        valid_citations = [
            SourceCitation(
                document_id=cit.document_id,
                document_name=cit.document_name,
                page=cit.page,
                chunk_id=cit.chunk_id,
                excerpt=cit.excerpt,
            )
            for cit in (msg.citations or [])
            if cit.document_id == owned_doc.id
        ]
        serialized_messages.append(
            ChatMessageResponse(
                id=msg.id,
                role=msg.role,
                content=msg.content,
                created_at=msg.created_at,
                sources=valid_citations,
            )
        )

    return ChatHistoryResponse(
        session_id=session.id,
        document_id=owned_doc.id,
        document_name=owned_doc.original_name,
        messages=serialized_messages,
    )


def list_user_chat_sessions(
    user_id: int,
    db: Session,
    page: int = 1,
    page_size: int = 20,
) -> ChatSessionListResponse:
    """List paginated chat sessions belonging to the authenticated user."""
    base_query = (
        db.query(
            ChatSession.id.label("session_id"),
            Document.id.label("document_id"),
            Document.original_name.label("document_name"),
            Document.file_type.label("file_type"),
            func.count(ChatMessage.id).label("message_count"),
            ChatSession.updated_at.label("last_updated"),
        )
        .join(Document, ChatSession.document_id == Document.id)
        .join(ChatMessage, ChatMessage.session_id == ChatSession.id)
        .filter(Document.user_id == user_id)
        .group_by(
            ChatSession.id,
            Document.id,
            Document.original_name,
            Document.file_type,
            ChatSession.updated_at,
        )
    )

    total = base_query.count()
    total_pages = (total + page_size - 1) // page_size if total > 0 else 0

    rows = (
        base_query.order_by(ChatSession.updated_at.desc(), ChatSession.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = [
        ChatSessionSummary(
            session_id=row.session_id,
            document_id=row.document_id,
            document_name=row.document_name,
            file_type=row.file_type,
            message_count=int(row.message_count),
            last_updated=row.last_updated,
        )
        for row in rows
    ]

    return ChatSessionListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def clear_document_chat_history(
    user_id: int,
    document_id: int,
    db: Session,
) -> ChatHistoryDeleteResponse:
    """Delete all messages (and cascaded citations) in an owned document's chat session."""
    owned_doc = _get_owned_document(user_id, document_id, db)
    session = (
        db.query(ChatSession)
        .filter(ChatSession.document_id == owned_doc.id)
        .first()
    )
    if session is not None:
        try:
            # Load messages so ORM cascade deletes ChatCitation rows cleanly on SQLite/MySQL too.
            msgs = db.query(ChatMessage).filter(ChatMessage.session_id == session.id).all()
            for msg in msgs:
                db.delete(msg)
            session.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
            db.commit()
        except Exception as exc:
            db.rollback()
            logger.exception("Failed to clear chat history for document %s", document_id)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Could not clear conversation history. Please try again.",
            ) from exc

    return ChatHistoryDeleteResponse(
        document_id=owned_doc.id,
        message="Conversation history cleared.",
    )
