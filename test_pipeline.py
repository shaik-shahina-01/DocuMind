
from backend.ocr_processor import extract_text_from_document
from backend.text_chunker import chunk_text


# Input document
file_path = "data/sample.pdf"


# Step 1: Extract text
print("Step 1: Extracting document text...")

text = extract_text_from_document(file_path)


# Step 2: Divide text into chunks
print("\nStep 2: Creating chunks...")

chunks = chunk_text(
    text,
    chunk_size=500,
    overlap=50
)


# Step 3: Display results
print("\n========== PIPELINE SUMMARY ==========")

print("Total extracted characters:", len(text))

print("Total chunks:", len(chunks))


for index, chunk in enumerate(chunks, start=1):

    print(f"\n--- Chunk {index} ---")

    print(chunk)
