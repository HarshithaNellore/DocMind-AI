# DocMind AI 🧠

DocMind AI is an AI-powered document assistant for uploading PDF, DOCX, and TXT files and asking questions about their content using retrieval-augmented generation (RAG). It is an actively developed application; review the deployment limitations below before exposing it to end users.

![DocMind AI Banner](https://img.shields.io/badge/Status-Active-success) ![Python](https://img.shields.io/badge/Python-3.12-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688) ![React](https://img.shields.io/badge/React-Vite-61DAFB) ![Streamlit](https://img.shields.io/badge/Streamlit-Legacy_UI-red)

## ✨ Key Features

- **Multi-Format Document Upload:** Seamlessly process PDF, DOCX, and TXT files.
- **Intelligent RAG Pipeline:** Uses `all-MiniLM-L6-v2` local embeddings and `ChromaDB` for fast, accurate vector search.
- **Conversational Memory:** Context-aware chat sessions.
- **Isolated Document Chats:** Every document has its own dedicated, database-persisted chat history. The AI never mixes contexts between different documents.
- **Account Authentication:** User registration and login backed by MySQL and `bcrypt` password hashing, with basic in-process login throttling.
- **Modern Frontend Migration (In Progress):** A React + Vite + Tailwind CSS frontend (`frontend/`) paired with a FastAPI backend layer (`api/`) that reuses the existing Python RAG, document processing, and database modules alongside the preserved Streamlit UI (`app.py`).

## 🛠️ Technology Stack

- **React Frontend:** React, Vite, Tailwind CSS, React Router DOM, Axios, Lucide React, React Hot Toast
- **API Layer:** FastAPI, Uvicorn, Pydantic Settings
- **Legacy UI (Preserved):** Streamlit, custom CSS
- **Backend/LLM Engine:** LangChain, Google Gemini API (`gemini-3.6-flash`)
- **Vector Database:** ChromaDB (local persistent storage for development)
- **Relational Database:** MySQL (User Auth, Metadata, Chat Session persistence)
- **Embeddings:** HuggingFace `sentence-transformers`
- **Document Processing:** PyMuPDF (fitz), python-docx

## 🔄 How React, FastAPI, and Python Modules Communicate

```text
React Frontend (http://localhost:5173)
  └── Axios client (frontend/src/services/api.js, VITE_API_BASE_URL=/api)
        └── Vite dev proxy (/api -> http://localhost:8000)
              └── FastAPI API Layer (api/main.py)
                    ├── api/routers/        (HTTP endpoints & validation)
                    ├── api/schemas/        (Pydantic request/response models)
                    ├── api/services/       (Integration layer)
                    └── Existing Python Business Logic (preserved)
                          ├── auth/                (MySQL + SQLAlchemy + bcrypt)
                          ├── document_processing/ (PyMuPDF, python-docx, chunking)
                          └── rag/                 (ChromaDB, all-MiniLM-L6-v2, Gemini)
```

- React sends API requests to `/api/*` via Axios (`frontend/src/services/api.js`).
- During local development, Vite proxies `/api/*` requests to FastAPI on `http://localhost:8000` (`frontend/vite.config.js`).
- FastAPI delegates business operations directly to `auth/`, `document_processing/`, and `rag/` without duplicating RAG or database logic in JavaScript.
- The original Streamlit app (`app.py`) continues to use the same shared Python modules.

## 🚀 Installation & Setup

### 1. Prerequisites
- Python 3.10+ (Python 3.12 recommended)
- Node.js 20+ and npm (for the React frontend)
- MySQL Server installed and running locally (or remotely)
- A Google Gemini API Key (Get one from [Google AI Studio](https://aistudio.google.com/))

### 2. Clone the Repository
```bash
git clone https://github.com/YOUR_USERNAME/docmind-ai.git
cd docmind-ai
```

### 3. Install Backend Dependencies
```bash
python -m venv .venv
# On Windows (Command Prompt):
.venv\Scripts\activate.bat
# On macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```
*(Note: Windows users may also need to run `pip install torchvision` to resolve optional dependency warnings from the transformers library).*

### 4. Install Frontend Dependencies
```bash
cd frontend
npm install
cd ..
```

### 5. Configuration
Create a `.env` file in the root directory based on `.env.example`:

```bash
# .env
GOOGLE_API_KEY="your_gemini_api_key_here"
MYSQL_URL="mysql+pymysql://docmind_app:YOUR_PASSWORD@localhost:3306/docmind_db"
MAX_FILE_SIZE_MB=50
DOCMIND_DATA_DIR=data

# FastAPI configuration
APP_ENV=development
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
JWT_SECRET_KEY=replace_with_a_long_random_secret
```

Optional frontend environment variables can be placed in `frontend/.env` based on `frontend/.env.example`:
```bash
VITE_API_BASE_URL=/api
VITE_AUTH_REQUIRED=false
```

### 6. Database Setup
Create the MySQL database if it doesn't exist:
```sql
CREATE DATABASE docmind_db;
```
*(The application builds the necessary tables on startup via `auth/database.py`.)*

## ▶️ Running the Application

### Option A: FastAPI + React Frontend (New Architecture)
Start the FastAPI backend from the repository root (with `.venv` activated):
```bash
uvicorn api.main:app --reload --port 8000
```

In a second terminal, start the React development server:
```bash
cd frontend
npm run dev
```
- React Frontend: `http://localhost:5173`
- FastAPI Interactive Docs (development only): `http://localhost:8000/api/docs`

### Checking API Health
With FastAPI running on port `8000`:
- **Liveness:** `GET http://localhost:8000/api/health` (or `http://localhost:5173/api/health` via the Vite proxy)
  ```json
  {
    "status": "ok",
    "service": "DocMind AI API",
    "version": "1.0.0",
    "environment": "development",
    "timestamp": "..."
  }
  ```
- **Readiness (verifies MySQL, ChromaDB, and embedding model):** `GET http://localhost:8000/api/health/ready`
  - Returns `200 OK` with `"status": "ready"` when MySQL, ChromaDB, and the preloaded `all-MiniLM-L6-v2` embedding singleton are healthy.
  - Returns `503 Service Unavailable` with `"status": "not_ready"` when any required dependency is unavailable.

### Option B: Legacy Streamlit Application (Preserved)
```bash
streamlit run app.py
```
The Streamlit application will be available at `http://localhost:8501`.

### Option C: Docker Compose (Production-Oriented Stack)

#### Prerequisites
- Docker Engine `24+` and Docker Compose v2 (`docker compose version`)
- A valid Google Gemini API key (`GOOGLE_API_KEY`)

#### Environment Setup
Copy `.env.example` to `.env` and populate secrets cleanly (never bake secrets into Docker images or commit `.env`):
- `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD`
- `GOOGLE_API_KEY`
- `JWT_SECRET_KEY` (32+ random characters in `APP_ENV=production`)
- `CORS_ORIGINS=http://localhost:8080`
- `PRELOAD_EMBEDDINGS=true` (eagerly loads `all-MiniLM-L6-v2` on startup)

#### Startup & Shutdown Commands
```bash
# Validate Compose syntax
docker compose config -q

# Build images and start MySQL, FastAPI backend (runs migrations automatically), and Nginx frontend
docker compose up --build -d

# Check container status, logs, and health
docker compose ps
docker compose logs -f backend

# Stop containers while PRESERVING MySQL and document/vector volumes
docker compose down
```
> **Warning:** Never run `docker compose down -v` against production or real user data — `-v` permanently deletes `mysql_data` and `docmind_data` volumes.

- React Frontend (unprivileged Nginx on container port `8080`): `http://localhost:8080`
- Nginx Liveness Probe: `http://localhost:8080/nginx-health`
- API Liveness via Nginx Proxy: `http://localhost:8080/api/health`
- API Readiness via Nginx Proxy: `http://localhost:8080/api/health/ready`
- MySQL runs isolated on `docmind_internal` without publishing port `3306` on the host.

#### Persistent Volumes
- `mysql_data` (`/var/lib/mysql`): Users, document metadata, chat sessions, chat messages, and source citations.
- `docmind_data` (`/app/data`): Uploaded files (`/app/data/uploads`), ChromaDB vector collections (`/app/data/chroma_db`), and HuggingFace cache (`/app/data/hf_cache`).

## 🔍 Database Migrations, Observability & Retrieval Strategy

### Safe Schema & Vector Migrations (Alembic + Backfill)
`auth/migrate.py` (`python -m auth.migrate`) upgrades fresh databases, legacy pre-Phase-8 databases (`users`/`documents`/`chat_sessions`/`chat_messages` created via `create_all()`), and Phase 8 databases safely and idempotently without dropping existing tables or rows:

```bash
# Local environment
python -m auth.migrate --backfill-vectors

# Running Docker Compose stack
docker compose exec -T backend python -m auth.migrate --backfill-vectors
```

To create or inspect Alembic revisions directly:
```bash
alembic current
alembic history
alembic upgrade head
```

### Backup & Rollback Procedure
1. **Back up MySQL before upgrading:**
   ```bash
   docker compose exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysqldump -u root --single-transaction "$MYSQL_DATABASE"' > backup_$(date +%Y%m%d_%H%M%S).sql
   ```
2. **Back up persistent uploads and ChromaDB volumes:**
   ```bash
   docker run --rm -v docmind_data:/data -v "${PWD}":/backup alpine tar czf /backup/docmind_data_$(date +%Y%m%d_%H%M%S).tar.gz -C /data .
   ```
3. **Rollback schema / data if needed:**
   ```bash
   # Downgrade Alembic revision if only schema rollback is needed
   docker compose exec -T backend alembic downgrade 0001_initial_schema

   # Or restore MySQL dump from step 1
   docker compose exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -u root "$MYSQL_DATABASE"' < backup_YYYYMMDD_HHMMSS.sql
   ```

### Troubleshooting
- **`backend` stays `starting` or `unhealthy`:** Check `docker compose logs backend` — cold downloading `all-MiniLM-L6-v2` into `HF_HOME` can take 30–60s on first start (`start_period: 60s`). Verify outbound access to HuggingFace Hub or warm the `docmind_data` volume.
- **`/api/health/ready` returns `503`:** Inspect which check is `"unavailable"` (`database`, `vector_store`, or `embeddings`) without guessing; verify `MYSQL_PASSWORD` matches the initialized volume and `DOCMIND_DATA_DIR=/app/data` is writable by UID `10001`.
- **Upload returns `413 Payload Too Large`:** Nginx sets `client_max_body_size 55m` matching `MAX_FILE_SIZE_MB=50`; ensure both match if increasing limits.

- **Request Tracing:** Every HTTP response includes an `X-Request-ID` header (echoed if provided cleanly, or generated as a UUID4 hex). Logs include `request_id` and `user_id` (`LOG_FORMAT=text` or `json`, `LOG_LEVEL=INFO`).
- **Legacy Vector Migration:** Pre-Phase-8 ChromaDB vectors lacking `document_id` metadata can be backfilled non-destructively in place via `python -m auth.migrate --backfill-vectors` (calling `rag.migration.backfill_document_ids(db)`).
- **Retrieval Feature Flag:** Production defaults to `RETRIEVAL_STRATEGY=semantic` (`k=5`). Experimental `RETRIEVAL_STRATEGY=hybrid_bm25_rrf` remains gated behind configuration until validated on a larger, multi-domain benchmark showing statistically significant MRR/nDCG improvements without latency or unanswerable regressions.

## 🧪 Running Tests & Checks

### Backend Tests
```bash
pytest -v
```

### Frontend Lint & Build
```bash
cd frontend
npm run lint
npm run build
```

## 📖 Usage Guide (Streamlit UI)

1. **Register/Login:** Create an account to secure your documents.
2. **Upload:** Navigate to the Upload page and drop in your PDFs, DOCXs, or TXT files. The pipeline will automatically extract the text, chunk it, and embed it into ChromaDB.
3. **Chat:** Navigate to the Chat page. Select a document from the dropdown to start a fresh, isolated chat session.
4. **Summarize:** Click the "Summarize Document" button to instantly get a high-level overview of the selected file.
5. **Manage:** View and delete your documents from the Dashboard. Deleting a document securely removes its file, vector embeddings, and entire chat history.

## Deployment notes

- Configure `MYSQL_URL` and `GOOGLE_API_KEY` as environment secrets. `MYSQL_URL` is required; the app intentionally has no passwordless database fallback. `MAX_FILE_SIZE_MB` and `DOCMIND_DATA_DIR` can be set in the environment.
- `.env` and local data directories are ignored by Git. Never commit real credentials. Use a least-privilege database account and rotate exposed secrets.
- In production, set `APP_ENV=production` and specify explicit `CORS_ORIGINS` origins.
- The default ChromaDB and upload directories are local disk. They are not suitable for ephemeral or multi-instance hosts. Before deploying there, use durable shared object storage and a production vector database, plus backups and restore procedures.
- `Base.metadata.create_all()` is currently used for local startup. Add schema migrations before evolving production databases. Back up the database before updates.
- Basic login throttling is in process memory and resets on restart; enforce rate limits at the reverse proxy or identity provider for a multi-worker deployment.
- Documents are sent to Google's Gemini service when users chat or request summaries. Publish a privacy/retention policy and obtain any required user consent before processing customer data.
- This authenticated app is not a public SEO landing page. If public discovery is required, add a separate landing site with metadata and robots directives. Streamlit's usage telemetry is disabled in `.streamlit/config.toml`; configure privacy-conscious product analytics and error monitoring explicitly if needed.
- Use an HTTPS reverse proxy, health checks, monitored logs, resource limits, and a tested backup/restore plan. The app has no dedicated offline mode; transient failures show retry guidance.

## Security note

Uploaded files are checked against the selected file type and size limit, and stored under generated internal names. This is not a malware scanning service. Keep uploads private, restrict access to storage, and define a retention/deletion policy before inviting real users.
