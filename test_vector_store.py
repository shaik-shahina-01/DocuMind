from backend.vector_store import (
    store_chunks,
    search_chunks,
    collection
)


sample_chunks = [
    """
    Artificial Intelligence is a field of computer science
    that focuses on building intelligent machines.
    """,

    """
    Machine Learning allows computers to learn patterns
    from data without being explicitly programmed.
    """,

    """
    Natural Language Processing helps computers understand
    and process human languages.
    """,

    """
    Deep Learning uses neural networks with multiple layers
    to learn complex patterns.
    """
]


# Step 1: Store chunks
print("\n========== STORING DOCUMENTS ==========")

stored_count = store_chunks(
    sample_chunks,
    "sample_ai_document"
)

print("Chunks stored:", stored_count)

print("Total records in database:", collection.count())


# Step 2: Search
print("\n========== SEMANTIC SEARCH ==========")

question = "How do computers learn from data?"

results = search_chunks(
    question,
    top_k=3
)

print("Question:", question)

for index, result in enumerate(results, start=1):

    print(f"\n--- Result {index} ---")

    print("Source:", result["source"])

    print("Chunk:", result["chunk_index"])

    print("Distance:", result["distance"])

    print("Text:", result["text"])


print("\nVector database test completed!")