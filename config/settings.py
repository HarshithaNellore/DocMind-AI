import os
from dotenv import load_dotenv

load_dotenv()

# Application
APP_NAME = "DocMind AI"
APP_VERSION = "1.0.0"

# Database
MYSQL_URL = os.getenv("MYSQL_URL", "mysql+pymysql://root:@localhost:3306/docmind_db")
CHROMA_DB_DIR = os.path.join("data", "chroma_db")
UPLOAD_DIR = os.path.join("data", "uploads")

# RAG & Embeddings
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
GEMINI_MODEL_NAME = "gemini-3.6-flash"
CHUNK_SIZE = 512
CHUNK_OVERLAP = 100

# File Upload
MAX_FILE_SIZE_MB = 50
SUPPORTED_EXTENSIONS = [".pdf", ".docx", ".txt"]

# Initialization
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(CHROMA_DB_DIR, exist_ok=True)
