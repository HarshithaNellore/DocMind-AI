import os
import pymupdf  # PyMuPDF
from docx import Document as DocxDocument
from langchain_core.documents import Document
from utils.logger import get_logger

logger = get_logger(__name__)

def load_pdf(file_path: str) -> list[Document]:
    """Extracts text from a PDF file using PyMuPDF and returns LangChain Documents."""
    documents = []
    try:
        doc = pymupdf.open(file_path)
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            text = page.get_text()
            if text.strip():
                metadata = {
                    "source": os.path.basename(file_path),
                    "page": page_num + 1,
                    "file_type": "pdf"
                }
                documents.append(Document(page_content=text, metadata=metadata))
        doc.close()
    except Exception as e:
        logger.error(f"Error loading PDF {file_path}: {e}")
        raise
    return documents

def load_docx(file_path: str) -> list[Document]:
    """Extracts text from a DOCX file."""
    try:
        doc = DocxDocument(file_path)
        full_text = []
        for para in doc.paragraphs:
            if para.text.strip():
                full_text.append(para.text)
        
        text = "\n".join(full_text)
        metadata = {
            "source": os.path.basename(file_path),
            "file_type": "docx"
        }
        return [Document(page_content=text, metadata=metadata)]
    except Exception as e:
        logger.error(f"Error loading DOCX {file_path}: {e}")
        raise

def load_txt(file_path: str) -> list[Document]:
    """Extracts text from a TXT file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
            
        metadata = {
            "source": os.path.basename(file_path),
            "file_type": "txt"
        }
        return [Document(page_content=text, metadata=metadata)]
    except Exception as e:
        logger.error(f"Error loading TXT {file_path}: {e}")
        raise

def load_document(file_path: str) -> list[Document]:
    """Router to load a document based on its extension."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == '.pdf':
        return load_pdf(file_path)
    elif ext == '.docx':
        return load_docx(file_path)
    elif ext == '.txt':
        return load_txt(file_path)
    else:
        raise ValueError(f"Unsupported file extension: {ext}")
