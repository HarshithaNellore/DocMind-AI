import os
import shutil
from document_processing.loaders import load_document
from document_processing.chunker import chunk_documents
from rag.vector_store import add_documents
from auth.database import SessionLocal
from auth.models import Document as DBDocument
from config.settings import UPLOAD_DIR
from utils.logger import get_logger

logger = get_logger(__name__)

class DocumentProcessor:
    def __init__(self, user_id: int):
        self.user_id = user_id

    def process_file(self, uploaded_file) -> DBDocument:
        """
        Orchestrates the full pipeline:
        1. Save temp file
        2. Load text
        3. Chunk text
        4. Embed and store in Chroma
        5. Save metadata to MySQL
        """
        original_name = uploaded_file.name
        file_ext = os.path.splitext(original_name)[1].lower()
        file_size_mb = uploaded_file.size / (1024 * 1024)
        
        # Save locally
        safe_filename = f"{self.user_id}_{original_name.replace(' ', '_')}"
        file_path = os.path.join(UPLOAD_DIR, safe_filename)
        
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
            
        logger.info(f"Saved file to {file_path}")

        try:
            # Load and chunk
            documents = load_document(file_path)
            
            page_count = len(documents) if file_ext == '.pdf' else None
            
            chunks = chunk_documents(documents, self.user_id)
            
            # Add to Vector Store
            add_documents(self.user_id, chunks)
            
            # Add to Database
            db = SessionLocal()
            try:
                db_doc = DBDocument(
                    filename=safe_filename,
                    original_name=original_name,
                    file_type=file_ext.replace('.', ''),
                    file_size=file_size_mb,
                    page_count=page_count,
                    user_id=self.user_id
                )
                db.add(db_doc)
                db.commit()
                db.refresh(db_doc)
                logger.info(f"Processed and saved document {original_name} to DB.")
                return db_doc
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Failed to process {original_name}: {e}")
            # Cleanup temp file on failure
            if os.path.exists(file_path):
                os.remove(file_path)
            raise e
