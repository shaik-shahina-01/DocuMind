
from backend.vector_store import search_chunks


print("\n========== DOCUMIND ADVANCED SEARCH ==========\n")

question = input(
    "Ask a question about your document: "
).strip()

query_variants = [
    "What confidentiality obligations must the vendor follow?",
    "What restrictions apply to processing and disclosing Protected Data?",
    "What happens if the vendor breaches confidentiality?",
    "What obligations apply to authorised persons processing Protected Data?"
]

results = search_chunks(
    question,
    top_k=5,
    query_variants=query_variants,
    max_results=8,
    use_mmr=True,
    expand_window=1
)

if not results:

    print("\nNo relevant results found.")

else:

    print("\nAdvanced retrieval results:\n")

    for index, result in enumerate(results, start=1):

        print(f"\n--- Match {index} ---")

        print("Source:", result["source"])
        print("Chunk:", result["chunk_index"])
        print("Page:", result["page_number"])
        print("Section:", result["section"])

        if result["is_expanded"]:
            print(
                "Result Type: Expanded neighbour of chunk",
                result["seed_chunk_index"]
            )
        else:
            print("Result Type: Direct retrieval")

        distance = result.get("distance")

        if distance is not None:
            print("Distance:", round(distance, 4))
        else:
            print("Distance: Not independently calculated")

        mmr_score = result.get("mmr_score")

        if mmr_score is not None:
            print("MMR Score:", round(mmr_score, 4))
        else:
            print("MMR Score: Not independently calculated")

        print("\nContent:")
        print(result["text"])

        print("-" * 60)

print("\n========== SEARCH COMPLETED ==========\n")
