import streamlit as st
from auth.database import SessionLocal
from auth.models import Document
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
        documents = db.query(Document).filter(Document.user_id == user_id).all()
        
        # Stats
        total_docs = len(documents)
        total_pages = sum(d.page_count for d in documents if d.page_count)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            render_stats_card("Documents", str(total_docs))
        with col2:
            render_stats_card("Total Pages", str(total_pages))
        with col3:
            # Placeholder for chat stats
            render_stats_card("Storage Used", f"{sum(d.file_size for d in documents):.2f} MB")
            
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("### Your Document Library")
        
        if not documents:
            st.info("You haven't uploaded any documents yet. Head to the Upload section to get started!")
        else:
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
                            # Delete from vector store
                            delete_document(user_id, doc.filename)
                            
                            # Delete file from disk
                            file_path = os.path.join(UPLOAD_DIR, doc.filename)
                            if os.path.exists(file_path):
                                os.remove(file_path)
                                
                            # Delete from DB
                            db.delete(doc)
                            db.commit()
                            st.success("Document deleted!")
                            st.rerun()
    finally:
        db.close()
