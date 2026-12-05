# DocMind AI 🧠

DocMind AI is an AI-powered document assistant for uploading PDF, DOCX, and TXT files and asking questions about their content using retrieval-augmented generation (RAG). It is an actively developed application; review the deployment limitations below before exposing it to end users.

![DocMind AI Banner](https://img.shields.io/badge/Status-Active-success) ![Python](https://img.shields.io/badge/Python-3.12-blue) ![Streamlit](https://img.shields.io/badge/Streamlit-1.38-red)

## ✨ Key Features

- **Multi-Format Document Upload:** Seamlessly process PDF, DOCX, and TXT files.
- **Intelligent RAG Pipeline:** Uses `all-MiniLM-L6-v2` local embeddings and `ChromaDB` for fast, accurate vector search.
- **Conversational Memory:** Context-aware chat sessions.
- **Isolated Document Chats:** Every document has its own dedicated, database-persisted chat history. The AI never mixes contexts between different documents.
- **Account authentication:** User registration and login backed by MySQL and `bcrypt` password hashing, with basic in-process login throttling.
- **Premium UI:** A clean, structured, enterprise-grade dark mode interface built on Streamlit with custom CSS.

## 🛠️ Technology Stack

- **Frontend:** Streamlit, custom CSS
- **Backend/LLM Engine:** LangChain, Google Gemini API (`gemini-3.6-flash`)
- **Vector Database:** ChromaDB (local persistent storage for development)
- **Relational Database:** MySQL (User Auth, Metadata, Chat Session persistence)
- **Embeddings:** HuggingFace `sentence-transformers`
- **Document Processing:** PyMuPDF (fitz), python-docx

## 🚀 Installation & Setup

### 1. Prerequisites
- Python 3.10+
- MySQL Server installed and running locally (or remotely)
- A Google Gemini API Key (Get one from [Google AI Studio](https://aistudio.google.com/))

### 2. Clone the Repository
```bash
git clone https://github.com/YOUR_USERNAME/docmind-ai.git
cd docmind-ai
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```
*(Note: Windows users may also need to run `pip install torchvision` to resolve optional dependency warnings from the transformers library).*

### 4. Configuration
Create a `.env` file in the root directory based on the provided `.env.example`:

```bash
# .env
GOOGLE_API_KEY="your_gemini_api_key_here"
MYSQL_URL="mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/docmind_db"
```

### 5. Database Setup
Create the MySQL database if it doesn't exist:
```sql
CREATE DATABASE docmind_db;
```
*(The application will automatically build the necessary tables on first launch).*

### 6. Run the Application
```bash
streamlit run app.py
```
The application will be available at `http://localhost:8501` (Streamlit's default port).

## 📖 Usage Guide

1. **Register/Login:** Create an account to secure your documents.
2. **Upload:** Navigate to the Upload page and drop in your PDFs, DOCXs, or TXT files. The pipeline will automatically extract the text, chunk it, and embed it into ChromaDB.
3. **Chat:** Navigate to the Chat page. Select a document from the dropdown to start a fresh, isolated chat session. 
4. **Summarize:** Click the "Summarize Document" button to instantly get a high-level overview of the selected file.
5. **Manage:** View and delete your documents from the Dashboard. Deleting a document securely removes its file, vector embeddings, and entire chat history.

## Deployment notes

- Configure `MYSQL_URL` and `GOOGLE_API_KEY` as environment secrets. `MYSQL_URL` is required; the app intentionally has no passwordless database fallback. `MAX_FILE_SIZE_MB` and `DOCMIND_DATA_DIR` can be set in the environment.
- `.env` and local data directories are ignored by Git. Never commit real credentials. Use a least-privilege database account and rotate exposed secrets.
- The default ChromaDB and upload directories are local disk. They are not suitable for ephemeral or multi-instance hosts. Before deploying there, use durable shared object storage and a production vector database, plus backups and restore procedures.
- `Base.metadata.create_all()` is currently used for local startup. Add schema migrations before evolving production databases. Back up the database before updates.
- Basic login throttling is in process memory and resets on restart; enforce rate limits at the reverse proxy or identity provider for a multi-worker deployment.
- Documents are sent to Google's Gemini service when users chat or request summaries. Publish a privacy/retention policy and obtain any required user consent before processing customer data.
- This authenticated Streamlit app is not a public SEO landing page. If public discovery is required, add a separate landing site with metadata and robots directives. Streamlit's usage telemetry is disabled in `.streamlit/config.toml`; configure privacy-conscious product analytics and error monitoring explicitly if needed.
- Use an HTTPS reverse proxy, health checks, monitored logs, resource limits, and a tested backup/restore plan. The app has no dedicated offline mode; transient failures show retry guidance.

## Security note

Uploaded files are checked against the selected file type and size limit, and stored under generated internal names. This is not a malware scanning service. Keep uploads private, restrict access to storage, and define a retention/deletion policy before inviting real users.
