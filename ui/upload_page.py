import streamlit as st
import os
from utils.logger import get_logger
from ui.components import render_header
from document_processing.processor import DocumentProcessor
from config.settings import MAX_FILE_SIZE_MB, SUPPORTED_EXTENSIONS

logger = get_logger(__name__)

def show_upload_page():
    render_header("Upload Documents", "Add new PDFs, DOCX, or TXT files to your knowledge base")
    
    user_id = st.session_state['user_id']
    processor = DocumentProcessor(user_id)
    
    st.markdown("""
    <div class="glass-card">
        <h3>Upload Guidelines</h3>
        <ul>
            <li>Supported formats: PDF, DOCX, TXT</li>
            <li>Maximum file size: 50MB per file</li>
            <li>Text extraction quality depends on the source document formatting</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)
    
    uploaded_files = st.file_uploader(
        "Drop files here to upload", 
        type=[ext.replace('.', '') for ext in SUPPORTED_EXTENSIONS],
        accept_multiple_files=True,
        help=f"Select PDF, DOCX, or TXT files up to {MAX_FILE_SIZE_MB} MB each."
    )
    
    if uploaded_files:
        if st.button("Process Documents", type="primary", use_container_width=True):
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            total_files = len(uploaded_files)
            
            for i, file in enumerate(uploaded_files):
                file_size_mb = file.size / (1024 * 1024)
                if file_size_mb > MAX_FILE_SIZE_MB:
                    st.error(f"{file.name} is larger than the {MAX_FILE_SIZE_MB} MB limit.")
                    continue
                    
                status_text.text(f"Processing {file.name} ({i+1}/{total_files})...")
                
                try:
                    with st.spinner(f"Extracting and embedding {file.name}..."):
                        processor.process_file(file)
                    st.success(f"Successfully processed {file.name}")
                except ValueError as e:
                    st.error(f"Could not process {file.name}: {e}")
                except Exception:
                    logger.exception("Upload processing failed for user %s", user_id)
                    st.error(f"Could not process {file.name}. Your file was not added; please retry or use a different file.")
                    
                progress_bar.progress((i + 1) / total_files)
                
            status_text.text("Processing finished. Review the status above for each file.")
