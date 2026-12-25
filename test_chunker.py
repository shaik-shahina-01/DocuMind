
from backend.text_chunker import chunk_text


sample_text = """
Artificial Intelligence is transforming the world.

Machine learning is a subset of Artificial Intelligence.
It allows computers to learn patterns from data.

Natural Language Processing helps computers
understand human language.

Retrieval Augmented Generation combines information
retrieval with language generation.
"""


chunks = chunk_text(
    sample_text,
    chunk_size=100,
    overlap=20
)


print("Total chunks:", len(chunks))


for index, chunk in enumerate(chunks, start=1):

    print(f"\n--- Chunk {index} ---")

    print(chunk)
