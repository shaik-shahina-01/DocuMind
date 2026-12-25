from backend.embedding_processor import (
    embed_document,
    embed_query
)


document = """
Artificial Intelligence enables computers
to learn patterns from data.
"""

question = "How do machines learn from information?"


print("\n========== DOCUMENT EMBEDDING ==========")

document_vector = embed_document(document)

print("Embedding generated successfully!")
print("Vector dimensions:", len(document_vector))
print("First five values:", document_vector[:5])


print("\n========== QUERY EMBEDDING ==========")

query_vector = embed_query(question)

print("Query embedding generated successfully!")
print("Vector dimensions:", len(query_vector))
print("First five values:", query_vector[:5])


print("\nEmbedding test completed!")