
from sentence_transformers import SentenceTransformer


# Load the local embedding model once
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

print("Loading local embedding model...")

model = SentenceTransformer(EMBEDDING_MODEL)

print("Local embedding model loaded successfully!")


def embed_document(text):
    """Generate an embedding for one document chunk."""

    if not text or not text.strip():
        raise ValueError("Document text cannot be empty.")

    embedding = model.encode(
        text,
        normalize_embeddings=True
    )

    return embedding.tolist()


def embed_documents(texts, batch_size=16):
    """Generate embeddings for multiple document chunks."""

    if not texts:
        return []

    if batch_size <= 0:
        raise ValueError("Batch size must be positive.")

    for text in texts:
        if not text or not text.strip():
            raise ValueError("Document chunks cannot be empty.")

    embeddings = model.encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        show_progress_bar=False
    )

    return embeddings.tolist()


def embed_query(question):
    """Generate an embedding for a user's question."""

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    embedding = model.encode(
        question,
        normalize_embeddings=True
    )

    return embedding.tolist()
