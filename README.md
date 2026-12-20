# DocMind AI

DocMind AI is a full-stack document intelligence and conversational Retrieval-Augmented Generation (RAG) web application. Users can register an account, upload PDF, DOCX, and TXT documents into a private workspace, ask grounded questions, generate document summaries, trace answers via inline source citations, and resume persistent conversation histories.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-8-646CFF?logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?logo=tailwindcss&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.4-4479A1?logo=mysql&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_Store-FF6F00)

---

## Key Features

- **Public Landing Page & Authenticated Workspace:** Public entry page at `/` (`LandingPage.jsx`) paired with protected routes (`/dashboard`, `/documents`, `/chat`, `/chat/:conversationId`, `/history`, `/settings`) and split-screen `/login` & `/register` pages.
- **JWT Authentication & Session Management:** Account registration and login backed by MySQL, `bcrypt` password hashing, PyJWT (`HS256` / `HS384` / `HS512`), `Cache-Control: no-store` on `/api/auth/*`, and per-IP/user sliding-window rate limiting.
- **Multi-Format Document Ingestion:** Validates actual file contents (PDF via PyMuPDF, DOCX via python-docx, UTF-8 TXT) up to 50 MB using bounded streaming uploads.
- **Strict User & Document Isolation:** Each user has a dedicated ChromaDB collection (`user_{user_id}_collection`) with chunks tagged by `document_id` (preventing collisions even on identical filenames) and deterministic chunk IDs (`doc_{document_id}_chunk_{chunk_idx}`).
- **Document-Scoped Conversational RAG:** Retrieves top-5 semantic chunks (`all-MiniLM-L6-v2` embeddings, 512-char chunks with 100-char overlap) filtered to the selected document and passes conversation history to Google Gemini (`gemini-3.6-flash` default, configurable via `GEMINI_MODEL_NAME`) with bounded transient-error retries.
- **Inline Source Citations & Persistence:** Assistant responses return supporting document name, page number (when available), chunk ID, and excerpt; citations are stored in MySQL (`chat_citations`) and restored on reload.
- **RAG Evaluation Suite:** Dedicated `evaluation/` module with 40 synthetic test cases across 10 categories, retrieval metrics (Precision@K, Recall@K, MRR, nDCG@K), answer/grounding metrics, and reproducible JSON/Markdown reporting.
- **Containerized Deployment & CI/CD:** Production-oriented Dockerfiles (non-root `appuser` / unprivileged `nginx`, CPU-only PyTorch), Docker Compose orchestration, Alembic schema migrations (`auth/migrate.py`), and GitHub Actions CI/CD (`.github/workflows/docker-verify.yml`).

---

## Architecture & Technology Stack

```text
Browser (http://localhost:8080 in Docker | http://localhost:5173 in Vite dev)
  └── React 19 + Vite + Tailwind CSS + Axios (frontend/)
        └── Nginx Reverse Proxy (nginx.conf) or Vite Dev Proxy (/api -> :8000)
              └── FastAPI API Layer (api/main.py)
                    ├── api/routers/        (auth, documents, chat, health)
                    ├── api/services/       (business orchestration & transactions)
                    ├── api/core/           (config, JWT security, rate limiting)
                    └── Core Python Modules
                          ├── auth/                (SQLAlchemy, MySQL pool, bcrypt, Alembic)
                          ├── document_processing/ (PyMuPDF, python-docx, RecursiveCharacterTextSplitter)
                          ├── rag/                 (HuggingFace all-MiniLM-L6-v2, ChromaDB, Gemini)
                          └── utils/               (structured JSON/text logging with X-Request-ID)
```

| Layer | Technologies |
|---|---|
| **Frontend** | React 19, Vite 8, Tailwind CSS 4, React Router DOM 7, Axios, Lucide React, React Hot Toast |
| **Backend API** | FastAPI, Uvicorn (`--proxy-headers`), Pydantic Settings, PyJWT, python-multipart |
| **Relational DB** | MySQL 8.4, SQLAlchemy 2, PyMySQL, Alembic |
| **Vector Store & Embeddings** | ChromaDB (`PersistentClient`), `langchain-huggingface`, `sentence-transformers` (`all-MiniLM-L6-v2`), CPU-only PyTorch (`Dockerfile.backend`) |
| **LLM & Orchestration** | LangChain, `langchain-google-genai` (Google Gemini API) |
| **Document Parsing** | PyMuPDF (`fitz`), `python-docx` |
| **Infrastructure & CI** | Docker, Docker Compose, unprivileged Nginx 1.27, GitHub Actions + GHCR |

---

## Project Structure

```text
DocMind AI/
├── alembic/                    # Alembic environment and schema migrations (0001, 0002)
├── alembic.ini                 # Alembic configuration
├── api/
│   ├── core/                   # Settings validation, JWT helpers, rate limiter
│   ├── dependencies/           # Request-scoped DB session & get_current_user
│   ├── routers/                # /api/auth, /api/documents, /api/chat, /api/health
│   ├── schemas/                # Pydantic request/response contracts
│   ├── services/               # Auth, document, chat, and health service layers
│   └── main.py                 # FastAPI app factory, lifespan, middleware, security headers
├── auth/
│   ├── auth_handler.py         # Input validation & credential verification
│   ├── database.py             # SQLAlchemy engine, pooling, CRUD helpers
│   ├── migrate.py              # Idempotent Alembic + Chroma document_id backfill CLI
│   └── models.py               # User, Document, ChatSession, ChatMessage, ChatCitation
├── config/
│   └── settings.py             # Environment-driven backend configuration & constants
├── document_processing/
│   ├── chunker.py              # Text splitting (512 chars, 100 overlap)
│   ├── loaders.py              # PDF, DOCX, TXT extraction
│   └── processor.py            # Ingestion pipeline (MySQL + ChromaDB + cleanup)
├── evaluation/
│   ├── dataset/                # Controlled synthetic documents & 40-case benchmark
│   ├── metrics/                # Retrieval & answer/grounding evaluators
│   ├── reports/                # Evaluation outputs & comparison reports
│   ├── cli.py                  # Evaluation CLI runner
│   └── runner.py               # Experiment & RAG evaluation orchestration
├── frontend/
│   ├── public/                 # Static favicon
│   └── src/
│       ├── assets/             # Bundled brand logo & auth illustrations
│       ├── components/         # Layout, auth route guards, landing & common UI components
│       ├── context/            # AuthContext & AppContext
│       ├── hooks/              # useAuth, useApp
│       ├── pages/              # LandingPage, Login, Register, Dashboard, Documents, ChatWorkspace, ChatHistory, Settings, NotFound
│       ├── services/           # Axios client & API modules
│       └── utils/              # Error parsing, formatting, navigation metadata
├── rag/
│   ├── chain.py                # Grounded QA & summary chains + transient Gemini retry
│   ├── embeddings.py           # Thread-safe all-MiniLM-L6-v2 singleton
│   ├── migration.py            # Safe legacy vector document_id backfill & reindex
│   ├── retriever.py            # Document-scoped ChromaDB retriever (+ optional BM25 RRF flag)
│   └── vector_store.py         # User-isolated ChromaDB collection & deletion helpers
├── tests/                      # Backend & evaluation pytest suite
├── utils/
│   └── logger.py               # Request-ID & user-ID context-aware text/JSON logger
├── .github/workflows/
│   └── docker-verify.yml       # Backend CI, Frontend CI, Compose E2E, GHCR publish
├── Dockerfile.backend          # Non-root Python 3.12-slim + CPU-only PyTorch image
├── Dockerfile.frontend         # Multi-stage Node 22 build -> unprivileged Nginx 1.27
├── docker-compose.yml          # MySQL 8.4 + FastAPI backend + Nginx frontend
├── nginx.conf                  # SPA routing, /api proxy, security headers, 55 MB cap
├── requirements.txt            # Production Python dependencies
├── requirements-dev.txt        # Development & test Python dependencies
└── .env.example                # Environment variable template
```

---

## Prerequisites

- **Local Development:**
  - Python `3.12` (recommended)
  - Node.js `20+` (`22` recommended) and `npm`
  - MySQL `8.x` server running locally or remotely
  - A Google Gemini API key from [Google AI Studio](https://aistudio.google.com/)
- **Docker Compose Deployment:**
  - Docker Engine `24+` and Docker Compose v2 (`docker compose version`)
  - A Google Gemini API key

---

## Local Setup

### 1. Clone the Repository
```bash
git clone https://github.com/HarshithaNellore/DocMind-AI.git
cd DocMind-AI
```

### 2. Configure Environment Variables
Copy the templates and fill in your credentials (never commit `.env` files):

```bash
cp .env.example .env
cp frontend/.env.example frontend/.env
```

Edit `.env` at the repository root (see [Environment Variable Configuration](#environment-variable-configuration) below). Ensure `MYSQL_URL` points to an existing MySQL database (e.g., `CREATE DATABASE docmind_db;`).

### 3. Install Backend Dependencies
```bash
python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Windows (Command Prompt):
.venv\Scripts\activate.bat
# macOS / Linux:
source .venv/bin/activate

# Recommended: install CPU-only PyTorch first to avoid large CUDA downloads
pip install --index-url https://download.pytorch.org/whl/cpu "torch>=2.10.0,<3.0.0"

# Install production + dev/test dependencies
pip install -r requirements-dev.txt
```

### 4. Initialize Database Schema
```bash
python -m auth.migrate
```

### 5. Install Frontend Dependencies
```bash
cd frontend
npm ci
cd ..
```

---

## Environment Variable Configuration

All variables are documented in [`.env.example`](.env.example) and [`frontend/.env.example`](frontend/.env.example).

| Variable | Required | Default | Description |
|---|---|---|---|
| `GOOGLE_API_KEY` | Yes | — | Google Gemini API key |
| `MYSQL_URL` | Yes (local) | — | SQLAlchemy URL, e.g. `mysql+pymysql://docmind_app:pass@localhost:3306/docmind_db` |
| `MYSQL_DATABASE` | Compose | `docmind_db` | MySQL database name for Compose |
| `MYSQL_USER` | Compose | `docmind_app` | MySQL application user for Compose |
| `MYSQL_PASSWORD` | Compose | — | MySQL user password (avoid unescaped `@`, `:`, `/`, `#`, `?`, `%`) |
| `MYSQL_ROOT_PASSWORD` | Compose | — | MySQL root password for Compose |
| `JWT_SECRET_KEY` | Prod: Yes | Ephemeral in dev | Strong 32+ character secret for signing JWTs |
| `JWT_ALGORITHM` | No | `HS256` | Allowed: `HS256`, `HS384`, `HS512` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `60` | JWT expiration window in minutes |
| `APP_ENV` | No | `development` | `development`, `production`, or `test` |
| `CORS_ORIGINS` | Prod: Yes | `http://localhost:5173,http://127.0.0.1:5173` (dev) | Comma-separated explicit origins (wildcards rejected in production) |
| `TRUSTED_PROXY_IPS` | No | `127.0.0.1,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16` | Trusted reverse-proxy CIDRs for Uvicorn `--proxy-headers` |
| `GEMINI_MODEL_NAME` | No | `gemini-3.6-flash` | Gemini model ID (can override e.g. `gemini-3.5-flash-lite`) |
| `GEMINI_TIMEOUT_SECONDS` | No | `45` | Upstream LLM request timeout (min 5s) |
| `GEMINI_MAX_RETRIES` | No | `2` | Bounded exponential backoff retries for transient LLM errors (`0–5`) |
| `PRELOAD_EMBEDDINGS` | No | `true` | Preload `all-MiniLM-L6-v2` during API startup |
| `RETRIEVAL_STRATEGY` | No | `semantic` | `semantic` (production default) or `hybrid_bm25_rrf` (experimental) |
| `MAX_FILE_SIZE_MB` | No | `50` | Maximum upload size (`1–50` MB) |
| `DOCMIND_DATA_DIR` | No | `data` | Directory for `uploads/`, `chroma_db/`, and HuggingFace cache |
| `LOG_LEVEL` / `LOG_FORMAT` | No | `INFO` / `text` | `DEBUG\|INFO\|WARNING\|ERROR` and `text\|json` |
| `RATE_LIMIT_ENABLED` | No | `true` | Enable in-process sliding-window rate limiting |
| `RATE_LIMIT_AUTH_PER_MINUTE` | No | `20` | Auth endpoint limit per IP/minute |
| `RATE_LIMIT_UPLOAD_PER_MINUTE` | No | `20` | Upload endpoint limit per user/minute |
| `RATE_LIMIT_CHAT_PER_MINUTE` | No | `30` | Chat & summarize limit per user/minute |
| `FRONTEND_PORT` | No | `8080` | Host port mapped to Nginx in Compose |
| `VITE_API_BASE_URL` | Frontend | `/api` | API base URL used by Axios |
| `VITE_AUTH_REQUIRED` | Frontend | `true` | Enforce client-side route guards (`ProtectedRoute`) |

---

## Running the Application

### Option 1: Local Development (FastAPI + React)
Start the FastAPI backend from the repository root:
```bash
uvicorn api.main:app --reload --port 8000
```

In a second terminal, start the Vite dev server:
```bash
cd frontend
npm run dev
```
- **Web App (Public Landing Page):** `http://localhost:5173`
- **Swagger / OpenAPI Docs (development only):** `http://localhost:8000/api/docs`

### Option 2: Docker Compose (Recommended Production-Like Stack)
Ensure `.env` includes `GOOGLE_API_KEY`, `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD`, `JWT_SECRET_KEY` (32+ chars), and `CORS_ORIGINS=http://localhost:8080`:

```bash
# Validate Compose configuration
docker compose config --quiet

# Build images and start MySQL, FastAPI (runs Alembic + vector backfill automatically), and Nginx
docker compose up -d --build

# Check container status and logs
docker compose ps
docker compose logs -f backend
```
- **Application URL:** `http://localhost:8080`
- **Nginx Liveness:** `http://localhost:8080/nginx-health`
- **API Readiness:** `http://localhost:8080/api/health/ready`
- **Stop containers (preserving `mysql_data` and `docmind_data` volumes):**
  ```bash
  docker compose down
  ```
> **Warning:** Never run `docker compose down -v` on environments with data you want to keep — `-v` permanently deletes `mysql_data` and `docmind_data`.

---

## API Overview

All protected routes require `Authorization: Bearer <jwt_access_token>`. Interactive docs are served at `/api/docs` when `APP_ENV=development` (disabled in `production`).

### Health
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/health` | Public | Lightweight API liveness status |
| `GET` | `/api/health/ready` | Public | Verifies MySQL, ChromaDB (`vector_store`), and preloaded `embeddings` (`200` ready / `503` not_ready) |

### Authentication
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/auth/register` | Public | Register account (`username`/`name`, `email`, `password` 12–72 bytes) and return JWT |
| `POST` | `/api/auth/login` | Public | Authenticate with email + password and return JWT |
| `GET` | `/api/auth/me` | Bearer | Return authenticated user profile |
| `POST` | `/api/auth/logout` | Public | Stateless logout confirmation (`revoked_server_side: false`; client discards token) |

### Documents
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/documents/upload` | Bearer | Multipart upload (`pdf`, `docx`, `txt` ≤ 50 MB), extract, chunk, embed, persist metadata |
| `GET` | `/api/documents` | Bearer | Paginated document list + library summary (`total_documents`, `total_pdf_pages`, `total_storage_mb`) |
| `GET` | `/api/documents/{document_id}` | Bearer | Get metadata for an owned document (`404` otherwise) |
| `DELETE` | `/api/documents/{document_id}` | Bearer | Delete owned document, its ChromaDB vectors, uploaded file, and chat session |

### Chat & RAG
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/chat/documents` | Bearer | List user's documents eligible for chat |
| `GET` | `/api/chat/history` | Bearer | Paginated list of user's chat sessions |
| `GET` | `/api/chat/{document_id}/history` | Bearer | Chronological messages and persisted citations for a document |
| `POST` | `/api/chat/{document_id}/messages` | Bearer | Ask a question grounded in the selected document; returns answer + citations |
| `POST` | `/api/chat/{document_id}/summarize` | Bearer | Generate a grounded summary for the selected document |
| `DELETE` | `/api/chat/{document_id}/history` | Bearer | Clear conversation history while keeping the document and embeddings |

---

## Testing & Evaluation

### Backend Automated Tests
```bash
pytest -v
```
Covers authentication, JWT security, document ingestion/isolation/deletion, chat & citation persistence, health/readiness probes, Alembic migrations, concurrency, production hardening, and RAG evaluation metrics.

### Frontend Lint & Build
```bash
cd frontend
npm run lint
npm run build
```

### RAG Evaluation Suite
Run retrieval and optional end-to-end RAG evaluation against the controlled 40-question dataset in `evaluation/dataset/`:

```bash
# Retrieval-only baseline + optimization experiments (no LLM calls required)
python -m evaluation.cli --mode experiments

# Full RAG evaluation (uses GOOGLE_API_KEY; optional LLM-as-a-judge)
python -m evaluation.cli --mode full --max-rag-cases 10 --use-judge
```
Outputs are written to `evaluation/reports/latest_evaluation.json` and `evaluation/reports/evaluation_comparison.md`.

---

## Backup, Restore & Migrations

Replace `<project>` with your Compose project prefix from `docker volume ls` (for example `docmindai`). Always test restores against a temporary database/directory first.

```bash
# 1. Run schema migrations + legacy vector document_id backfill
docker compose exec -T backend python -m auth.migrate --backfill-vectors

# 2. Online MySQL backup
docker compose exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysqldump -u root --single-transaction --routines --triggers "$MYSQL_DATABASE"' > backup_$(date +%Y%m%d_%H%M%S).sql

# 3. Restore MySQL (stop backend writers first)
docker compose stop backend
docker compose exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -u root "$MYSQL_DATABASE"' < backup_YYYYMMDD_HHMMSS.sql
docker compose start backend

# 4. Back up uploads & ChromaDB (stop backend briefly for SQLite WAL consistency)
docker compose stop backend
docker run --rm -v <project>_docmind_data:/data -v "${PWD}":/backup alpine tar czf /backup/docmind_data_$(date +%Y%m%d_%H%M%S).tar.gz -C /data chroma_db uploads
docker compose start backend
```

### CI/CD & GHCR Publishing
[`.github/workflows/docker-verify.yml`](.github/workflows/docker-verify.yml) runs `backend-ci` (`pytest`), `frontend-ci` (`npm run lint` + `npm run build`), and `docker-compose-verify` on pull requests and pushes to `main`. On pushes to `main` or `v*.*.*` tags, `publish-ghcr` publishes `ghcr.io/<owner>/<repo>-backend` and `ghcr.io/<owner>/<repo>-frontend` using `GITHUB_TOKEN` (requires **Read and write** workflow permissions in GitHub repository settings).

---

## Screenshots

> Screenshots are not yet committed to the repository. Add captures under `docs/screenshots/` and link them below:

| View | Placeholder |
|---|---|
| **Public Landing Page** | *Add `docs/screenshots/landing.png`* |
| **Login & Register** | *Add `docs/screenshots/auth.png`* |
| **Dashboard** | *Add `docs/screenshots/dashboard.png`* |
| **Documents Library** | *Add `docs/screenshots/documents.png`* |
| **Chat Workspace & Inline Citations** | *Add `docs/screenshots/chat.png`* |

---

## Current Limitations & Future Improvements

- **Stateless JWT Logout:** Tokens are discarded client-side (`localStorage`) on sign-out without a server-side revocation list; short token lifetimes (`ACCESS_TOKEN_EXPIRE_MINUTES=60`) mitigate exposure.
- **Single-Host Local Volumes:** Uploads and ChromaDB (`PersistentClient`) are stored on local disk/Docker volumes, suitable for single-node deployments rather than multi-replica horizontal scaling without shared object storage and a client/server vector database.
- **In-Process Rate Limiting:** Sliding-window limits live in Python process memory and reset on restart; place an edge reverse proxy / WAF in front of Nginx for multi-worker rate enforcement and TLS termination.
- **One Chat Session per Document:** The current schema enforces a 1:1 `ChatSession` per `Document` (`unique=True`); supporting multiple independent threads per document would require a schema migration.
- **Synchronous Responses & Plain-Text Chat Rendering:** Chat responses wait for full Gemini completion rather than streaming over SSE, and assistant messages render as plain pre-wrapped text rather than parsed Markdown.
- **Experimental Hybrid Retrieval:** BM25 + semantic RRF (`RETRIEVAL_STRATEGY=hybrid_bm25_rrf`) remains gated behind configuration until benchmarked on a larger multi-domain corpus.
