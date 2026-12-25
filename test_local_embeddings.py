
from sentence_transformers import SentenceTransformer

print("Loading local embedding model...")

model = SentenceTransformer("all-MiniLM-L6-v2")

texts = [
    "The vendor must protect confidential information.",
    "The company must maintain data security."
]

embeddings = model.encode(texts)

print("Number of embeddings:", len(embeddings))
print("Embedding dimensions:", len(embeddings[0]))
print("Local embedding test successful!")
