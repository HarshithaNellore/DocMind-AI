import streamlit as st
from ui.components import render_header
from rag.retriever import get_retriever
from rag.chain import get_conversational_rag_chain, get_summary_chain
from auth.database import SessionLocal
from auth.models import Document, ChatSession, ChatMessage
from langchain_core.messages import HumanMessage, AIMessage
from datetime import datetime
from utils.logger import get_logger

logger = get_logger(__name__)


# ─── Database helpers ────────────────────────────────────────────────

def _get_or_create_session(db, document_id: int) -> ChatSession:
    """Return the ChatSession for a document, creating one if it doesn't exist."""
    session = db.query(ChatSession).filter(ChatSession.document_id == document_id).first()
    if session is None:
        session = ChatSession(document_id=document_id)
        db.add(session)
        db.commit()
        db.refresh(session)
    return session


def _load_messages(db, session_id: int) -> list[ChatMessage]:
    """Load the latest 200 messages, ordered chronologically."""
    latest = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(200)
        .all()
    )
    return list(reversed(latest))


def _save_message(db, session_id: int, role: str, content: str):
    """Persist a single message to the database."""
    msg = ChatMessage(session_id=session_id, role=role, content=content)
    db.add(msg)
    # Also touch the session's updated_at
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if session:
        session.updated_at = datetime.utcnow()
    db.commit()


def _clear_messages(db, session_id: int):
    """Delete all messages in a session."""
    db.query(ChatMessage).filter(ChatMessage.session_id == session_id).delete()
    db.commit()


def _db_messages_to_langchain(db_messages: list[ChatMessage]) -> list:
    """Convert DB message rows to LangChain message objects."""
    lc_messages = []
    for m in db_messages:
        if m.role == "user":
            lc_messages.append(HumanMessage(content=m.content))
        else:
            lc_messages.append(AIMessage(content=m.content))
    return lc_messages


# ─── Main page ───────────────────────────────────────────────────────

def show_chat_page():
    render_header("DocMind Assistant", "Chat with your documents")

    user_id = st.session_state["user_id"]

    # ── Fetch user's documents ───────────────────────────────────────
    db = SessionLocal()
    try:
        user_docs = db.query(Document).filter(Document.user_id == user_id).order_by(Document.upload_date.desc()).all()
    finally:
        db.close()

    if not user_docs:
        st.info("You haven't uploaded any documents yet. Head to the Upload section first.")
        return

    # Build lookup structures — keyed by document.id (unique, stable)
    docs_by_id = {doc.id: doc for doc in user_docs}

    # ── Document selector ────────────────────────────────────────────
    col_chat, col_controls = st.columns([3, 1])

    with col_controls:
        selected_display = st.selectbox(
            "📂 Chat with:",
            list(docs_by_id),
            format_func=lambda doc_id: docs_by_id[doc_id].original_name,
            key="doc_chat_selector",
        )
        active_doc = docs_by_id[selected_display]
        active_doc_id = active_doc.id
        active_filename = active_doc.filename
        selected_display = active_doc.original_name

        # ── Load this document's session & messages from DB ──────────
        db = SessionLocal()
        try:
            chat_session = _get_or_create_session(db, active_doc_id)
            session_id = chat_session.id
            db_messages = _load_messages(db, session_id)
        finally:
            db.close()

        # Action buttons
        if st.button("🗑️ Clear Chat", use_container_width=True):
            st.session_state["pending_clear_chat"] = session_id
        if st.session_state.get("pending_clear_chat") == session_id:
            st.warning("Clear the full conversation for this document?")
            confirm, cancel = st.columns(2)
            if confirm.button("Confirm clear", key=f"confirm_clear_{session_id}"):
                st.session_state.pop("pending_clear_chat", None)
                db = SessionLocal()
                try:
                    _clear_messages(db, session_id)
                finally:
                    db.close()
                st.rerun()
            if cancel.button("Cancel", key=f"cancel_clear_{session_id}"):
                st.session_state.pop("pending_clear_chat", None)
                st.rerun()

        if st.button("📄 Summarize", use_container_width=True, type="primary"):
            with st.spinner("Generating summary..."):
                try:
                    retriever = get_retriever(user_id, active_filename, document_id=active_doc_id)
                    docs = retriever.invoke("summarize the main points")
                    summary_chain = get_summary_chain()
                    response = summary_chain.invoke({"context": docs})

                    db = SessionLocal()
                    try:
                        _save_message(db, session_id, "user", f"Summarize {selected_display}")
                        _save_message(db, session_id, "assistant", response)
                    finally:
                        db.close()
                    st.rerun()
                except Exception:
                    logger.exception("Document summary failed for user %s", user_id)
                    st.error("The summary could not be generated. Check your connection and try again.")

        st.markdown("---")
        st.caption(f"💬 **{selected_display}**")
        st.caption(f"Messages: {len(db_messages)}")

    # ── Display chat history (from DB, for THIS document only) ───────
    with col_chat:
        if not db_messages:
            st.info(f"Start a conversation with **{selected_display}**. Ask a question or request a summary.")
        else:
            for msg in db_messages:
                if msg.role == "user":
                    with st.chat_message("user"):
                        st.write(msg.content)
                else:
                    with st.chat_message("assistant"):
                        st.write(msg.content)

    # ── Chat input ───────────────────────────────────────────────────
    if prompt := st.chat_input(f"Ask about {selected_display}..."):
        # Save user message to DB immediately
        db = SessionLocal()
        try:
            _save_message(db, session_id, "user", prompt)
        finally:
            db.close()

        with st.chat_message("user"):
            st.write(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    # Build LangChain history from DB (excludes the prompt we just saved)
                    lc_history = _db_messages_to_langchain(db_messages[-20:])

                    retriever = get_retriever(user_id, active_filename, document_id=active_doc_id)
                    rag_chain = get_conversational_rag_chain(retriever)

                    response = rag_chain.invoke({
                        "input": prompt,
                        "chat_history": lc_history,
                    })

                    answer = response["answer"]
                    st.write(answer)

                    # Save assistant response to DB
                    db = SessionLocal()
                    try:
                        _save_message(db, session_id, "assistant", answer)
                    finally:
                        db.close()

                except Exception:
                    logger.exception("Chat response failed for user %s", user_id)
                    st.error("A response could not be generated. Your question is saved; check your connection and try again.")
