
# DocuMind – AI-Powered Document Assistant

DocuMind is an AI-powered document question-answering application that enables users to upload PDF documents and retrieve relevant information through natural-language queries.

It uses Retrieval-Augmented Generation (RAG) to retrieve relevant document content and generate context-aware answers supported by source references.

## Features

- PDF document upload and processing
- Text extraction with OCR fallback
- Text chunking and semantic search
- Local embedding generation
- ChromaDB vector storage
- Multi-Query Retrieval and Maximal Marginal Relevance (MMR)
- Context expansion for improved retrieval
- AI-generated answers using Gemini
- Document-specific and multi-document question answering
- Source references with page information
- Persistent document and conversation history
- Create, reopen, rename and delete conversations
- Input validation and unsupported-question handling

## Technology Stack

- Python
- FastAPI
- Google Gemini API
- Sentence Transformers
- ChromaDB
- SQLite
- PyMuPDF
- Tesseract OCR
- HTML, CSS and JavaScript

## Architecture

1. Upload a PDF document.
2. Extract text using PyMuPDF, with OCR fallback when required.
3. Divide extracted content into smaller chunks.
4. Generate embeddings using Sentence Transformers.
5. Store document embeddings in ChromaDB.
6. Retrieve relevant content using semantic search and retrieval techniques.
7. Generate answers using Gemini based on retrieved document context.
8. Display answers with source references and page information.

## Project Structure

```text
DocuMind/
├── app/
├── backend/
├── frontend/
├── data/
├── main.py
├── requirements.txt
├── DOCUMIND_TEST_RESULTS.md
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/shaik-shahina-01/DocuMind.git
cd DocuMind
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file in the project root and add your Gemini API key using the environment variable name expected by the application.

Never publish your actual API key.

### 6. Install Tesseract OCR

Install Tesseract OCR separately and configure its executable path in the application if required.

### 7. Run the application

```bash
uvicorn main:app --reload
```

Open:

```text
http://127.0.0.1:8000/index.html
```

## Data and Security

- API keys are stored in environment variables.
- Local databases, uploaded documents and vector-store data are excluded from version control.
- Users should provide their own Gemini API key.

## Project Status

Completed core RAG functionality, document management, conversation history and final application testing.
