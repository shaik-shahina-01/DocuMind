from fastapi.staticfiles import StaticFiles
from pathlib import Path
from uuid import uuid4
import shutil

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.ocr_processor import extract_pages_from_document
from backend.text_chunker import chunk_pages
from backend.vector_store import store_chunks, collection, delete_source_chunks
from backend.answer_generator import answer_question

from backend.document_store import (
    initialize_database,
    save_document,
    get_all_documents,
    get_document_by_id,
    delete_document_record,
    sync_existing_documents,
)

from backend.chat_store import (
    initialize_chat_history,
    save_chat_exchange,
    get_chat_history,
    create_conversation,
    get_conversation,
    get_all_conversations,
    rename_conversation,
    delete_conversation,
    get_latest_conversation_id,
)

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="DocuMind API",
    description="AI-powered document question answering using RAG",
    version="1.1.0",
)

initialize_database()
initialize_chat_history()
sync_existing_documents(collection, UPLOAD_DIR)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500", "http://localhost:5500",
        "http://127.0.0.1:5501", "http://localhost:5501",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "Welcome to DocuMind API!", "status": "running"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "database_records": collection.count()}


@app.post("/upload")
def upload_document(file: UploadFile = File(...)):
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(status_code=400, detail="Please upload a PDF file.")

    document_id = str(uuid4())
    original_name = Path(file.filename).name
    source_name = f"{document_id}_{original_name}"
    saved_path = UPLOAD_DIR / source_name

    try:
        with saved_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        pages = extract_pages_from_document(saved_path)
        if not pages:
            raise ValueError("No pages could be extracted.")

        chunks = chunk_pages(pages, chunk_size=500, overlap=50)
        if not chunks:
            raise ValueError("No text chunks were created.")

        stored_count = store_chunks(chunks, source_name)
        save_document(
            document_id=document_id,
            filename=original_name,
            source_name=source_name,
            pages_processed=len(pages),
            chunks_created=len(chunks),
            chunks_stored=stored_count,
        )

        return {
            "message": "Document uploaded and processed successfully!",
            "document_id": document_id,
            "filename": original_name,
            "pages_processed": len(pages),
            "chunks_created": len(chunks),
            "chunks_stored": stored_count,
        }
    except Exception as error:
        if saved_path.exists():
            saved_path.unlink()
        raise HTTPException(
            status_code=500,
            detail=f"Document processing failed: {str(error)}",
        )
    finally:
        file.file.close()


class QuestionRequest(BaseModel):
    question: str
    source_name: str | None = None
    conversation_id: str


@app.post("/ask")
def ask_question(request: QuestionRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Please enter a valid question.")
    if collection.count() == 0:
        raise HTTPException(status_code=400, detail="Please upload a document first.")

    conversation = get_conversation(request.conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    if request.source_name is not None:
        source_name = request.source_name.strip()
        if not source_name:
            raise HTTPException(status_code=400, detail="Invalid document selection.")
        matching_document = collection.get(where={"source": source_name}, include=[])
        if not matching_document["ids"]:
            raise HTTPException(status_code=404, detail="Selected document was not found.")
    else:
        source_name = None

    try:
        answer = answer_question(request.question, source_filter=source_name)
        save_chat_exchange(request.question, answer, request.conversation_id)
        return {
            "question": request.question,
            "answer": answer,
            "source_name": source_name,
            "conversation_id": request.conversation_id,
        }
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Question processing failed: {str(error)}",
        )


@app.get("/documents")
def document_history():
    try:
        documents = get_all_documents()
        return {"total_documents": len(documents), "documents": documents}
    except Exception as error:
        raise HTTPException(status_code=500, detail=f"Could not retrieve document history: {str(error)}")


@app.delete("/documents/{document_id}")
def remove_document(document_id: str):
    doc = get_document_by_id(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    source_name = doc["source_name"]
    if Path(source_name).name != source_name:
        raise HTTPException(status_code=400, detail="Stored document path is invalid.")

    saved_path = UPLOAD_DIR / source_name
    try:
        removed_chunks = delete_source_chunks(source_name)
        if saved_path.exists():
            saved_path.unlink()
        delete_document_record(document_id)
        return {
            "message": "Document deleted successfully.",
            "document_id": document_id,
            "filename": doc["filename"],
            "chunks_deleted": removed_chunks,
        }
    except Exception as error:
        raise HTTPException(status_code=500, detail=f"Could not delete document: {str(error)}")


@app.get("/conversations")
def list_conversations():
    conversations = get_all_conversations()
    return {"total_conversations": len(conversations), "conversations": conversations}


class ConversationCreateRequest(BaseModel):
    title: str | None = "New conversation"


class ConversationRenameRequest(BaseModel):
    title: str


@app.post("/conversations")
def add_conversation(request: ConversationCreateRequest):
    try:
        conversation = create_conversation(request.title)
        return {"conversation": conversation}
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.patch("/conversations/{conversation_id}")
def update_conversation(conversation_id: str, request: ConversationRenameRequest):
    try:
        updated = rename_conversation(conversation_id, request.title)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    if not updated:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"conversation": get_conversation(conversation_id)}


@app.delete("/conversations/{conversation_id}")
def remove_conversation(conversation_id: str):
    if not delete_conversation(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"message": "Conversation deleted successfully.", "conversation_id": conversation_id}


@app.get("/chat-history")
def chat_history(conversation_id: str | None = None):
    if conversation_id and not get_conversation(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found.")
    messages = get_chat_history(conversation_id)
    return {"total_messages": len(messages), "messages": messages}


app.mount(
    "/",
    StaticFiles(directory=str(BASE_DIR / "frontend"), html=True),
    name="frontend",
)
