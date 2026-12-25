
from backend.ocr_processor import extract_pages_from_document
from backend.text_chunker import chunk_pages

pages = extract_pages_from_document("data/sample.pdf")

chunks = chunk_pages(
    pages,
    chunk_size=500,
    overlap=50
)

print("\n========== SECTION CHUNKING TEST ==========\n")

for chunk in chunks:
    section = chunk["section"]

    if section.startswith("4."):
        print(
            f'Page: {chunk["page_number"]} | '
            f'Section: {section} | '
            f'Chunk: {chunk["chunk_index"]}'
        )
        print(chunk["text"][:250])
        print("-" * 60)

print("\nTotal chunks:", len(chunks))

