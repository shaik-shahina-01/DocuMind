
from backend.embedding_processor import embed_documents

texts = [
    "The vendor must protect confidential information.",
    "Personal data must be processed only for agreed purposes.",
    "Security incidents must be reported without undue delay."
]

embeddings = embed_documents(texts, batch_size=2)

print("\n========== BATCH EMBEDDING TEST ==========")
print("Input chunks:", len(texts))
print("Generated embeddings:", len(embeddings))
print("First embedding dimensions:", len(embeddings[0]))

assert len(embeddings) == len(texts)
assert all(len(vector) == len(embeddings[0]) for vector in embeddings)

print("SUCCESS: Each chunk received its own embedding.")
