
from backend.ocr_processor import extract_text_from_document
from backend.text_chunker import chunk_text


file_path = "data/sample.pdf"


# Stage 1: Extract document text
print("\nSTEP 1: DOCUMENT EXTRACTION")

text = extract_text_from_document(file_path)


# Stage 2: Chunk extracted text
print("\nSTEP 2: TEXT CHUNKING")

chunks = chunk_text(
    text,
    chunk_size=500,
    overlap=50
)


# Stage 3: Display results
print("\n========== DOCUMIND PIPELINE ==========")

print("Total characters:", len(text))

print("Total chunks:", len(chunks))


for index, chunk in enumerate(chunks, start=1):

    print(f"\n--- Chunk {index} ---")

    print(chunk)


print("\nDocument processing completed!")
