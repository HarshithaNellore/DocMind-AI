import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Application
APP_NAME = "DocMind AI"
APP_VERSION = "1.0.0"

# Database
MYSQL_URL = os.getenv("MYSQL_URL")
if not MYSQL_URL:
    raise RuntimeError("MYSQL_URL is required. Set it in the environment or local .env file.")

DATA_DIR = Path(os.getenv("DOCMIND_DATA_DIR", "data")).resolve()
CHROMA_DB_DIR = str(DATA_DIR / "chroma_db")
UPLOAD_DIR = str(DATA_DIR / "uploads")

# RAG & Embeddings
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
GEMINI_MODEL_NAME = os.getenv("GEMINI_MODEL_NAME", "gemini-3.6-flash")
GEMINI_TIMEOUT_SECONDS = int(os.getenv("GEMINI_TIMEOUT_SECONDS", "45"))
RETRIEVAL_STRATEGY = os.getenv("RETRIEVAL_STRATEGY", "semantic").strip().lower()
CHUNK_SIZE = 512
CHUNK_OVERLAP = 100

# File Upload
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "50"))
if not 1 <= MAX_FILE_SIZE_MB <= 50:
    raise ValueError("MAX_FILE_SIZE_MB must be between 1 and 50 to match the Streamlit server upload cap.")
SUPPORTED_EXTENSIONS = [".pdf", ".docx", ".txt"]

# Initialization
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(CHROMA_DB_DIR, exist_ok=True)
