# DocMind AI 🧠

DocMind AI is an AI-powered document assistant for uploading PDF, DOCX, and TXT files and asking questions about their content using retrieval-augmented generation (RAG). It is an actively developed application; review the deployment limitations below before exposing it to end users.

![DocMind AI Banner](https://img.shields.io/badge/Status-Active-success) ![Python](https://img.shields.io/badge/Python-3.12-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688) ![React](https://img.shields.io/badge/React-Vite-61DAFB)

## ✨ Key Features

- **Public Landing Page & Authenticated Workspace:** Dedicated public landing page (`/`) for visitors paired with protected Dashboard, Documents, Chat Workspace, Chat History, and Settings routes.
- **Multi-Format Document Upload:** Seamlessly process PDF, DOCX, and TXT files.
- **Intelligent RAG Pipeline:** Uses `all-MiniLM-L6-v2` local embeddings and `ChromaDB` for fast, document-isolated vector search with inline source citations.
- **Conversational Memory:** Context-aware, database-persisted chat sessions with restored historical citations.
- **Account Authentication:** JWT authentication backed by MySQL and `bcrypt` password hashing, `Cache-Control: no-store` on auth responses, and sliding-window rate limiting.

## 🛠️ Technology Stack

- **Frontend:** React, Vite, Tailwind CSS, React Router DOM, Axios, Lucide React, React Hot Toast
- **API Layer:** FastAPI, Uvicorn, Pydantic Settings
- **Backend/LLM Engine:** LangChain, Google Gemini API (`gemini-3.6-flash`)
- **Vector Database:** ChromaDB (persistent storage per user collection)
- **Relational Database:** MySQL + SQLAlchemy + Alembic migrations
- **Embeddings:** HuggingFace `sentence-transformers` (`all-MiniLM-L6-v2`, CPU-only PyTorch in production Docker)
- **Document Processing:** PyMuPDF, python-docx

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
- In Docker Compose, unprivileged Nginx (`nginx.conf`) serves the React bundle and proxies `/api/*` to FastAPI with forwarded IP headers (`--proxy-headers`).
- FastAPI delegates business operations directly to `auth/`, `document_processing/`, and `rag/`.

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

# Optional CPU-only PyTorch (smaller/faster install without CUDA wheels):
pip install --index-url https://download.pytorch.org/whl/cpu "torch>=2.10.0,<3.0.0"

# Production runtime dependencies:
pip install -r requirements.txt

# Development & test dependencies (includes pytest, httpx, PyYAML):
pip install -r requirements-dev.txt
```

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

### Option A: Local Development (FastAPI + React)
Start the FastAPI backend from the repository root (with `.venv` activated):
```bash
python -m auth.migrate
uvicorn api.main:app --reload --port 8000
```

In a second terminal, start the React development server:
```bash
cd frontend
npm run dev
```
- Public Landing & React App: `http://localhost:5173`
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

### Option B: Docker Compose (Production-Oriented Stack)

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

### Backup, Restore & Recovery Procedure

> **Important:** Replace `<project>` with your Docker Compose project prefix from `docker volume ls` (for example, `docmindai` yields `docmindai_docmind_data` and `docmindai_mysql_data`). Always test restores against a **temporary** database/directory before touching live data.

1. **Back up MySQL (online consistent snapshot via `--single-transaction`):**
   ```bash
   docker compose exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysqldump -u root --single-transaction --routines --triggers "$MYSQL_DATABASE"' > backup_$(date +%Y%m%d_%H%M%S).sql
   ```
   *(Verified in Phase 8.5 against a live Compose stack and restored into a temporary database with matching row counts for `users`, `documents`, `chat_sessions`, `chat_messages`, `chat_citations`, and `alembic_version`.)*

2. **Restore MySQL:**
   ```bash
   # Stop backend writers first during a live restore
   docker compose stop backend
   docker compose exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -u root "$MYSQL_DATABASE"' < backup_YYYYMMDD_HHMMSS.sql
   docker compose start backend
   ```
   *Limitation:* `--single-transaction` is consistent for InnoDB tables; MySQL DDL running concurrently with `mysqldump` should be avoided. For point-in-time recovery, enable binary logs separately.

3. **Back up ChromaDB and uploaded files (stop backend briefly for SQLite consistency):**
   ```bash
   docker compose stop backend
   docker run --rm -v <project>_docmind_data:/data -v "${PWD}":/backup alpine tar czf /backup/docmind_data_$(date +%Y%m%d_%H%M%S).tar.gz -C /data chroma_db uploads
   docker compose start backend
   ```
   *(Archive creation and isolated extraction into a temporary `chromadb.PersistentClient` path verified in Phase 8.5 with matching collection and chunk IDs. Stopping `backend` avoids copying an active SQLite WAL file mid-write.)*

4. **Restore ChromaDB and uploaded files:**
   ```bash
   docker compose stop backend
   docker run --rm -v <project>_docmind_data:/data -v "${PWD}":/backup alpine sh -c 'rm -rf /data/chroma_db /data/uploads && tar xzf /backup/docmind_data_YYYYMMDD_HHMMSS.tar.gz -C /data && chown -R 10001:10001 /data/chroma_db /data/uploads'
   docker compose start backend
   ```
   *Limitation:* Keep MySQL and `docmind_data` backups taken from the same maintenance window so `documents.id` rows match `document_id` metadata in ChromaDB and filenames in `uploads/`. Always re-verify `/api/health/ready` after restore.

5. **Application Restart (preserving persistent volumes):**
   ```bash
   docker compose restart mysql backend
   docker compose ps
   curl -fsS http://localhost:8080/api/health/ready
   ```

6. **Database Migration:**
   ```bash
   docker compose exec -T backend python -m auth.migrate --backfill-vectors
   docker compose exec -T backend alembic current
   ```

7. **Deployment Rollback:**
   ```bash
   # Roll back schema revision only (destructive if dropping chat_citations with existing rows — back up first!)
   docker compose exec -T backend alembic downgrade 0001_initial_schema

   # Roll back application code to a previous image tag / Git commit
   git checkout <previous-stable-tag-or-commit>
   docker compose up -d --build
   ```
   *Limitation:* Full rollback across a destructive schema downgrade requires restoring the matching pre-upgrade MySQL dump from step 1. The backend Compose entrypoint runs `python -m auth.migrate --backfill-vectors` automatically on start, so ensure the target commit matches the database revision.

### Troubleshooting
- **`backend` stays `starting` or `unhealthy`:** Check `docker compose logs backend` — cold downloading `all-MiniLM-L6-v2` into `HF_HOME` can take 30–60s on first start (`start_period: 60s`). Verify outbound access to HuggingFace Hub or warm the `docmind_data` volume.
- **`/api/health/ready` returns `503`:** Inspect which check is `"unavailable"` (`database`, `vector_store`, or `embeddings`) without guessing; verify `MYSQL_PASSWORD` matches the initialized volume and `DOCMIND_DATA_DIR=/app/data` is writable by UID `10001`.
- **Upload returns `413 Payload Too Large`:** Nginx sets `client_max_body_size 55m` matching `MAX_FILE_SIZE_MB=50`; ensure both match if increasing limits.

- **Request Tracing:** Every HTTP response includes an `X-Request-ID` header (echoed if provided cleanly, or generated as a UUID4 hex). Logs include `request_id` and `user_id` (`LOG_FORMAT=text` or `json`, `LOG_LEVEL=INFO`).
- **Legacy Vector Migration:** Pre-Phase-8 ChromaDB vectors lacking `document_id` metadata can be backfilled non-destructively in place via `python -m auth.migrate --backfill-vectors` (calling `rag.migration.backfill_document_ids(db)`).
- **Retrieval Feature Flag:** Production defaults to `RETRIEVAL_STRATEGY=semantic` (`k=5`). Experimental `RETRIEVAL_STRATEGY=hybrid_bm25_rrf` remains gated behind configuration until validated on a larger, multi-domain benchmark showing statistically significant MRR/nDCG improvements without latency or unanswerable regressions.

## 🔄 CI/CD & GHCR Image Publishing

[`.github/workflows/docker-verify.yml`](.github/workflows/docker-verify.yml) runs on pull requests to `main`, pushes to `main` or `v*.*.*` tags, and manual dispatch:

1. **`backend-ci`:** Installs CPU-only PyTorch + `requirements-dev.txt` and runs `pytest -v`.
2. **`frontend-ci`:** Installs `frontend/` dependencies with `npm ci` and runs `npm run lint` + `npm run build`.
3. **`docker-compose-verify`:** Validates `docker compose config`, builds and boots the full Compose stack against MySQL, and verifies multi-user isolation, duplicate-filename isolation, Alembic migrations, and restart persistence.
4. **`publish-ghcr`:** Runs **only** on trusted `push` events to `main` or `v*.*.*` release tags (never on pull requests), building and pushing:
   - `ghcr.io/<owner>/<repo>-backend`
   - `ghcr.io/<owner>/<repo>-frontend`
   - Tags: semantic version (`v1.2.3`, `1.2`), commit `sha-<short>`, and `latest` (on the default branch only).

### Enabling GHCR Permissions in GitHub
In your GitHub repository: **Settings → Actions → General → Workflow permissions**, ensure **Read and write permissions** is enabled (or `packages: write` in the workflow `GITHUB_TOKEN` scope is permitted by your organization) so `publish-ghcr` can push packages to `ghcr.io`.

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

## Deployment notes

- Configure `MYSQL_URL` and `GOOGLE_API_KEY` as environment secrets. `MYSQL_URL` is required; the app intentionally has no passwordless database fallback. `MAX_FILE_SIZE_MB`, `DOCMIND_DATA_DIR`, and `TRUSTED_PROXY_IPS` can be set in the environment.
- `.env` and local data directories are ignored by Git. Never commit real credentials. Use a least-privilege database account and rotate exposed secrets.
- In production, set `APP_ENV=production` and specify explicit `CORS_ORIGINS` origins.
- The default ChromaDB and upload directories are local disk. They are not suitable for ephemeral or multi-instance hosts. Before deploying there, use durable shared object storage and a production vector database, plus backups and restore procedures.
- Docker Compose runs Alembic migrations automatically via `python -m auth.migrate --backfill-vectors`. Always back up MySQL and `docmind_data` before upgrades.
- Uvicorn enables `--proxy-headers` restricted to `TRUSTED_PROXY_IPS` (loopback/RFC1918 private networks by default) so Nginx forwarded IPs work for per-IP rate limiting without trusting spoofed headers from untrusted clients. In-process rate limiting resets on restart and is per-worker; add edge rate limits at the reverse proxy/WAF for multi-worker deployments.
- Documents are sent to Google's Gemini service when users chat or request summaries. Publish a privacy/retention policy and obtain any required user consent before processing customer data.
- Use an HTTPS reverse proxy, health checks, monitored logs, resource limits, and a tested backup/restore plan. The app has no dedicated offline mode; transient failures show retry guidance.

## Security note

Uploaded files are checked against the selected file type and size limit, and stored under generated internal names. This is not a malware scanning service. Keep uploads private, restrict access to storage, and define a retention/deletion policy before inviting real users.
