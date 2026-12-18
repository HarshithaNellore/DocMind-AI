import streamlit as st
from auth.database import SessionLocal
from auth.models import Document
from sqlalchemy import func
from ui.components import render_header, render_stats_card
from rag.vector_store import delete_document
import os
from config.settings import UPLOAD_DIR
from utils.logger import get_logger

logger = get_logger(__name__)

def show_dashboard():
    """Renders the main dashboard."""
    render_header("Dashboard", "Overview of your document library")
    
    user_id = st.session_state['user_id']
    
    db = SessionLocal()
    try:
        base_query = db.query(Document).filter(Document.user_id == user_id)
        
        # Stats
        total_docs = base_query.count()
        total_pages = db.query(func.coalesce(func.sum(Document.page_count), 0)).filter(Document.user_id == user_id).scalar()
        storage_mb = db.query(func.coalesce(func.sum(Document.file_size), 0)).filter(Document.user_id == user_id).scalar()
        page_size = 20
        page_count = max(1, (total_docs + page_size - 1) // page_size)
        current_page = min(st.session_state.get("library_page", 1), page_count)
        documents = base_query.order_by(Document.upload_date.desc()).offset((current_page - 1) * page_size).limit(page_size).all()
        
        col1, col2, col3 = st.columns(3)
        with col1:
            render_stats_card("Documents", str(total_docs))
        with col2:
            render_stats_card("Total Pages", str(total_pages))
        with col3:
            # Placeholder for chat stats
            render_stats_card("Storage Used", f"{storage_mb:.2f} MB")
            
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("### Your Document Library")
        
        if not documents:
            st.info("You haven't uploaded any documents yet. Head to the Upload section to get started!")
        else:
            st.caption(f"Showing {len(documents)} of {total_docs} documents")
            for doc in documents:
                with st.container(border=True):
                    col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
                    with col1:
                        st.markdown(f"**{doc.original_name}**")
                        st.caption(f"Uploaded on {doc.upload_date.strftime('%Y-%m-%d %H:%M')}")
                    with col2:
                        st.markdown(f"{doc.file_type.upper()}")
                    with col3:
                        st.markdown(f"{doc.file_size:.2f} MB")
                    with col4:
                        if st.button("Delete", key=f"del_{doc.id}", type="secondary"):
                            st.session_state["pending_delete"] = doc.id
                            st.rerun()
                    if st.session_state.get("pending_delete") == doc.id:
                        st.warning(f"Delete {doc.original_name} and its chat history? This cannot be undone.")
                        yes, no = st.columns(2)
                        if yes.button("Confirm delete", key=f"confirm_del_{doc.id}"):
                            try:
                                # Re-fetch by both identifiers so a stale UI cannot delete another user's file.
                                owned_doc = db.query(Document).filter_by(id=doc.id, user_id=user_id).first()
                                if owned_doc:
                                    delete_document(user_id, owned_doc.filename, document_id=owned_doc.id)
                                    file_path = os.path.join(UPLOAD_DIR, os.path.basename(owned_doc.filename))
                                    if os.path.exists(file_path):
                                        os.remove(file_path)
                                    db.delete(owned_doc)
                                    db.commit()
                                st.session_state.pop("pending_delete", None)
                                st.rerun()
                            except Exception:
                                db.rollback()
                                logger.exception("Document deletion failed for document %s", doc.id)
                                st.error("The document could not be deleted. Please try again.")
                        if no.button("Cancel", key=f"cancel_del_{doc.id}"):
                            st.session_state.pop("pending_delete", None)
                            st.rerun()
            if page_count > 1:
                previous, page_label, following = st.columns([1, 2, 1])
                if previous.button("← Previous", disabled=current_page == 1):
                    st.session_state["library_page"] = current_page - 1
                    st.rerun()
                page_label.caption(f"Page {current_page} of {page_count}")
                if following.button("Next →", disabled=current_page == page_count):
                    st.session_state["library_page"] = current_page + 1
                    st.rerun()
    finally:
        db.close()
