import os
import uuid
import zipfile
import io
import pymupdf

from document_processing.loaders import load_document
from document_processing.chunker import chunk_documents
from rag.vector_store import add_documents, delete_document
from auth.database import SessionLocal
from auth.models import Document as DBDocument
from config.settings import UPLOAD_DIR, MAX_FILE_SIZE_MB, SUPPORTED_EXTENSIONS
from utils.logger import get_logger

logger = get_logger(__name__)


class DocumentProcessor:
    def __init__(self, user_id: int):
        self.user_id = user_id

    def process_file(self, uploaded_file) -> DBDocument:
        original_name = os.path.basename(uploaded_file.name).strip()
        file_ext = os.path.splitext(original_name)[1].lower()
        content = uploaded_file.getbuffer()
        if file_ext not in SUPPORTED_EXTENSIONS:
            raise ValueError("This file type is not supported.")
        if not original_name or len(original_name) > 255:
            raise ValueError("The file name is invalid or too long.")
        if not content:
            raise ValueError("The selected file is empty.")
        if len(content) > MAX_FILE_SIZE_MB * 1024 * 1024:
            raise ValueError(f"Files must be {MAX_FILE_SIZE_MB} MB or smaller.")

        # Check the actual file format before passing untrusted bytes to parsers.
        if file_ext == ".pdf" and not bytes(content[:1024]).lstrip().startswith(b"%PDF-"):
            raise ValueError("The file content does not look like a valid PDF.")
        if file_ext == ".docx" and not zipfile.is_zipfile(uploaded_file):
            raise ValueError("The file content does not look like a valid DOCX document.")
        if file_ext == ".docx":
            try:
                with zipfile.ZipFile(io.BytesIO(content)) as archive:
                    members = archive.infolist()
                    expanded_size = sum(member.file_size for member in members)
                    if expanded_size > 200 * 1024 * 1024 or any(
                        member.file_size > 10 * 1024 * 1024
                        and member.file_size / max(member.compress_size, 1) > 100
                        for member in members
                    ):
                        raise ValueError("This DOCX expands beyond the safe processing limit.")
            except zipfile.BadZipFile as exc:
                raise ValueError("The DOCX archive is invalid.") from exc
        if file_ext == ".txt":
            try:
                bytes(content).decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                raise ValueError("Text files must use UTF-8 encoding.") from exc

        # Internal names are generated, never derived from user supplied paths.
        safe_filename = f"{self.user_id}_{uuid.uuid4().hex}{file_ext}"
        file_path = os.path.join(UPLOAD_DIR, safe_filename)
        vector_write_started = False
        try:
            with open(file_path, "wb") as output:
                output.write(content)
            if file_ext == ".pdf":
                with pymupdf.open(file_path) as pdf:
                    if len(pdf) > 1000:
                        raise ValueError("PDFs are limited to 1,000 pages.")
            documents = load_document(file_path)
            if sum(len(doc.page_content) for doc in documents) > 5_000_000:
                raise ValueError("This document contains too much extracted text to process safely.")
            if not any(doc.page_content.strip() for doc in documents):
                raise ValueError("No readable text was found in this file. Scanned PDFs may need OCR first.")

            page_count = len(documents) if file_ext == ".pdf" else None
            chunks = chunk_documents(documents, self.user_id)
            if not chunks:
                raise ValueError("No searchable text could be extracted from this file.")

            # Ensure vector metadata uses the generated unique document key.
            for chunk in chunks:
                chunk.metadata["source"] = safe_filename
            vector_write_started = True
            add_documents(self.user_id, chunks)

            db = SessionLocal()
            try:
                db_doc = DBDocument(
                    filename=safe_filename,
                    original_name=original_name,
                    file_type=file_ext[1:],
                    file_size=len(content) / (1024 * 1024),
                    page_count=page_count,
                    user_id=self.user_id,
                )
                db.add(db_doc)
                db.commit()
                db.refresh(db_doc)
                return db_doc
            except Exception:
                db.rollback()
                raise
            finally:
                db.close()
        except Exception as exc:
            if vector_write_started:
                try:
                    delete_document(self.user_id, safe_filename)
                except Exception:
                    logger.exception("Could not clean up vector data for failed document %s", safe_filename)
            if os.path.exists(file_path):
                os.remove(file_path)
            logger.exception("Failed to process uploaded document %s", safe_filename)
            raise exc
