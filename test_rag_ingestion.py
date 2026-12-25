
from pathlib import Path

from backend.ocr_processor import (
    extract_pages_from_document
)

from backend.text_chunker import chunk_pages

from backend.vector_store import (
    store_chunks,
    collection
)


# Select document
file_path = Path("data/sample.pdf")


# STEP 1: Extract pages
print("\n========== STEP 1: PAGE EXTRACTION ==========")

pages = extract_pages_from_document(file_path)

print("Total pages:", len(pages))

for page in pages:
    print(
        f"Page {page['page_number']}: "
        f"{len(page['text'])} characters"
    )


# STEP 2: Create metadata-aware chunks
print("\n========== STEP 2: CHUNKING ==========")

chunks = chunk_pages(
    pages,
    chunk_size=500,
    overlap=50
)

print("Total chunks:", len(chunks))


# STEP 3: Generate embeddings and store
print("\n========== STEP 3: VECTOR STORAGE ==========")

stored_count = store_chunks(
    chunks,
    file_path.name
)

print("Chunks stored:", stored_count)


# STEP 4: Check database
print("\n========== STEP 4: DATABASE STATUS ==========")

print("Total records:", collection.count())


# STEP 5: Inspect metadata
print("\n========== STEP 5: METADATA CHECK ==========")

sample_records = collection.get(
    where={"source": file_path.name},
    limit=5,
    include=["documents", "metadatas"]
)

for document, metadata in zip(
    sample_records["documents"],
    sample_records["metadatas"]
):

    print("\nSource:", metadata["source"])
    print("Chunk:", metadata["chunk_index"])
    print("Page:", metadata["page_number"])
    print("Section:", metadata["section"])
    print("Text:", document[:150])


print("\nDocument ingestion completed!")
