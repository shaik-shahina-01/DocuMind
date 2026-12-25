
from backend.vector_store import search_chunks

questions = [
    "What is DocuMind about?",
    "Describe the purpose and functionality of DocuMind.",
    "What problem does DocuMind solve and what are its main features?"
]

for question in questions:
    print("\n" + "=" * 80)
    print("QUESTION:", question)
    print("=" * 80)

    results = search_chunks(
        question,
        top_k=5,
        max_results=5,
        use_mmr=False,
        expand_window=0
    )

    if not results:
        print("No results found.")
        continue

    for index, result in enumerate(results, start=1):
        print(f"\n--- RESULT {index} ---")
        print("Document:", result.get("source"))
        print("Page:", result.get("page_number"))
        print("Section:", result.get("section"))
        print("Chunk:", result.get("chunk_index"))
        print("Distance:", result.get("distance"))
        print("Text:", result.get("text"))
        print("Metadata:", result)