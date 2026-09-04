# DocMind AI 🧠

DocMind AI is a production-ready, AI-powered document assistant that allows users to upload PDF, DOCX, and TXT files and ask questions about their content in natural language. It leverages **Retrieval-Augmented Generation (RAG)** to analyze uploaded documents, find the most relevant information, and use Google's Gemini AI to generate accurate, context-based answers.

![DocMind AI Banner](https://img.shields.io/badge/Status-Active-success) ![Python](https://img.shields.io/badge/Python-3.12-blue) ![Streamlit](https://img.shields.io/badge/Streamlit-1.38-red)

## ✨ Key Features

- **Multi-Format Document Upload:** Seamlessly process PDF, DOCX, and TXT files.
- **Intelligent RAG Pipeline:** Uses `all-MiniLM-L6-v2` local embeddings and `ChromaDB` for fast, accurate vector search.
- **Conversational Memory:** Context-aware chat sessions.
- **Isolated Document Chats:** Every document has its own dedicated, database-persisted chat history. The AI never mixes contexts between different documents.
- **Secure Authentication:** Full user registration and login system backed by MySQL and `bcrypt` password hashing.
- **Premium UI:** A clean, structured, enterprise-grade dark mode interface built on Streamlit with custom CSS.

## 🛠️ Technology Stack

- **Frontend:** Streamlit, Custom HTML/CSS
- **Backend/LLM Engine:** LangChain, Google Gemini API (`gemini-3.6-flash`)
- **Vector Database:** ChromaDB (Local persistent storage)
- **Relational Database:** MySQL (User Auth, Metadata, Chat Session persistence)
- **Embeddings:** HuggingFace `sentence-transformers`
- **Document Processing:** PyMuPDF (fitz), python-docx

## 🚀 Installation & Setup

### 1. Prerequisites
- Python 3.9+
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
The application will be available at `http://localhost:8502`.

## 📖 Usage Guide

1. **Register/Login:** Create an account to secure your documents.
2. **Upload:** Navigate to the Upload page and drop in your PDFs, DOCXs, or TXT files. The pipeline will automatically extract the text, chunk it, and embed it into ChromaDB.
3. **Chat:** Navigate to the Chat page. Select a document from the dropdown to start a fresh, isolated chat session. 
4. **Summarize:** Click the "Summarize Document" button to instantly get a high-level overview of the selected file.
5. **Manage:** View and delete your documents from the Dashboard. Deleting a document securely removes its file, vector embeddings, and entire chat history.

## 🔒 Security Note
This project uses `.gitignore` to prevent sensitive files like your `.env` (containing API keys and DB passwords) and local `data/` folders from being pushed to version control. Never commit your `.env` file!
