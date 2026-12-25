
import time

import chromadb
import numpy as np

from backend.embedding_processor import (
    embed_document,
    embed_documents,
    embed_query
)


# Persistent ChromaDB client
chroma_client = chromadb.PersistentClient(
    path="chroma_db"
)

collection = chroma_client.get_or_create_collection(
    name="documind_documents_local",
    metadata={"hnsw:space": "cosine"}
)


def store_chunks(chunks, source_name):
    """
    Generate embeddings in batches and store document chunks.

    Existing records belonging to the same source are replaced
    only after all new embeddings have been generated.
    """

    start_time = time.perf_counter()

    if not chunks:
        raise ValueError("No chunks were provided.")

    ids = []
    documents = []
    metadatas = []

    preparation_start = time.perf_counter()

    for index, chunk in enumerate(chunks):

        if isinstance(chunk, str):
            text = chunk
            page_number = 0
            section = "General"

        else:
            text = chunk["text"]
            page_number = chunk.get("page_number", 0)
            section = chunk.get("section", "General")

        if not text or not text.strip():
            continue

        ids.append(f"{source_name}_{index}")
        documents.append(text)

        metadatas.append({
            "source": source_name,
            "chunk_index": index,
            "page_number": page_number,
            "section": section
        })

    preparation_time = time.perf_counter() - preparation_start

    if not ids:
        raise ValueError("No valid text chunks were found.")

    embedding_start = time.perf_counter()

    embeddings = embed_documents(
        documents,
        batch_size=16
    )

    embedding_time = time.perf_counter() - embedding_start

    deletion_start = time.perf_counter()

    existing = collection.get(
        where={"source": source_name},
        include=[]
    )

    if existing["ids"]:
        collection.delete(ids=existing["ids"])

    deletion_time = time.perf_counter() - deletion_start

    storage_start = time.perf_counter()

    collection.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=documents,
        metadatas=metadatas
    )

    storage_time = time.perf_counter() - storage_start

    total_time = time.perf_counter() - start_time

    print("\n========== INGESTION PERFORMANCE ==========")
    print(f"Source: {source_name}")
    print(f"Chunks stored: {len(ids)}")
    print(f"Preparation time: {preparation_time:.2f} seconds")
    print(f"Embedding time: {embedding_time:.2f} seconds")
    print(f"Deletion time: {deletion_time:.2f} seconds")
    print(f"ChromaDB storage time: {storage_time:.2f} seconds")
    print(f"Total store_chunks time: {total_time:.2f} seconds")
    print("===========================================\n")

    return len(ids)


def cosine_similarity(vector_a, vector_b):
    """Calculate cosine similarity."""

    vector_a = np.asarray(vector_a, dtype=float)
    vector_b = np.asarray(vector_b, dtype=float)

    denominator = (
        np.linalg.norm(vector_a)
        * np.linalg.norm(vector_b)
    )

    if denominator == 0:
        return 0.0

    return float(
        np.dot(vector_a, vector_b) / denominator
    )


def apply_mmr(
    candidates,
    query_vectors,
    max_results=8,
    lambda_mult=0.7
):
    """
    Maximum Marginal Relevance.

    Balances relevance and diversity.
    """

    if not candidates:
        return []

    selected = []
    remaining = candidates.copy()

    while remaining and len(selected) < max_results:

        best_candidate = None
        best_score = float("-inf")

        for candidate in remaining:

            relevance = max(
                cosine_similarity(
                    candidate["embedding"],
                    query_vector
                )
                for query_vector in query_vectors
            )

            if selected:

                redundancy = max(
                    cosine_similarity(
                        candidate["embedding"],
                        chosen["embedding"]
                    )
                    for chosen in selected
                )

            else:
                redundancy = 0.0

            score = (
                lambda_mult * relevance
                - (1 - lambda_mult) * redundancy
            )

            if score > best_score:
                best_score = score
                best_candidate = candidate

        if best_candidate is None:
            break

        best_candidate["mmr_score"] = best_score

        selected.append(best_candidate)

        selected_key = (
            best_candidate["source"],
            best_candidate["chunk_index"]
        )

        remaining = [
            candidate
            for candidate in remaining
            if (
                candidate["source"],
                candidate["chunk_index"]
            ) != selected_key
        ]

    return selected


def expand_context(selected_chunks, window=1):
    """
    Retrieve neighbouring chunks.

    Original retrieval scores are kept separate from
    the scores of expanded neighbouring chunks.
    """

    if not selected_chunks:
        return []

    sources = {
        chunk["source"]
        for chunk in selected_chunks
    }

    source_chunks = {}

    for source in sources:

        stored = collection.get(
            where={"source": source},
            include=["documents", "metadatas"]
        )

        source_chunks[source] = {}

        for document, metadata in zip(
            stored["documents"],
            stored["metadatas"]
        ):

            index = metadata["chunk_index"]

            source_chunks[source][index] = {
                "text": document,
                "source": source,
                "chunk_index": index,
                "page_number": metadata.get("page_number", 0),
                "section": metadata.get("section", "General")
            }

    expanded = {}

    for chunk in selected_chunks:

        source = chunk["source"]
        chunk_index = chunk["chunk_index"]

        available = source_chunks[source]

        for index in range(
            chunk_index - window,
            chunk_index + window + 1
        ):

            if index not in available:
                continue

            neighbour = available[index]
            key = (source, index)

            is_expanded = index != chunk_index

            result_item = {
                **neighbour,
                "distance": (
                    chunk["distance"]
                    if not is_expanded else None
                ),
                "mmr_score": (
                    chunk.get("mmr_score", 0)
                    if not is_expanded else None
                ),
                "is_expanded": is_expanded,
                "seed_chunk_index": chunk_index,
                "seed_distance": chunk["distance"],
                "seed_mmr_score": chunk.get("mmr_score", 0)
            }

            if (
                key not in expanded
                or result_item["seed_mmr_score"]
                > expanded[key]["seed_mmr_score"]
            ):
                expanded[key] = result_item

    return sorted(
        expanded.values(),
        key=lambda item: (
            item["source"],
            item["chunk_index"]
        )
    )


def search_chunks(
    question,
    top_k=5,
    query_variants=None,
    max_results=8,
    use_mmr=True,
    expand_window=1,
    source_filter=None
):
    """
    Advanced retrieval:

    Multi-query + MMR + context expansion.

    source_filter:
        None  -> Search across all uploaded documents.
        Name  -> Search only the specified document.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if top_k <= 0 or max_results <= 0:
        raise ValueError("Retrieval limits must be positive.")

    if expand_window < 0:
        raise ValueError("Context window cannot be negative.")

    if collection.count() == 0:
        return []

    # Build optional ChromaDB metadata filter.
    retrieval_filter = None

    if source_filter is not None:

        if not isinstance(source_filter, str) or not source_filter.strip():
            raise ValueError("Invalid document source filter.")

        source_filter = source_filter.strip()

        retrieval_filter = {
            "source": source_filter
        }

        # Check whether the selected document exists.
        matching_documents = collection.get(
            where=retrieval_filter,
            include=[]
        )

        if not matching_documents["ids"]:
            return []

        available_count = len(matching_documents["ids"])

    else:
        available_count = collection.count()

    search_queries = [question]

    if query_variants:
        search_queries.extend(
            query for query in query_variants
            if query and query.strip()
        )

    query_vectors = []
    candidates = {}

    for search_query in search_queries:

        query_vector = embed_query(search_query)

        query_vectors.append(query_vector)

        result = collection.query(
            query_embeddings=[query_vector],
            n_results=min(top_k, available_count),
            where=retrieval_filter,
            include=[
                "documents",
                "metadatas",
                "distances",
                "embeddings"
            ]
        )

        documents = result["documents"][0]
        distances = result["distances"][0]
        metadatas = result["metadatas"][0]
        embeddings = result["embeddings"][0]

        for document, distance, metadata, embedding in zip(
            documents,
            distances,
            metadatas,
            embeddings
        ):

            source = metadata["source"]
            chunk_index = metadata["chunk_index"]

            key = (source, chunk_index)

            candidate = {
                "text": document,
                "distance": float(distance),
                "source": source,
                "chunk_index": chunk_index,
                "page_number": metadata.get("page_number", 0),
                "section": metadata.get("section", "General"),
                "embedding": embedding
            }

            if (
                key not in candidates
                or distance < candidates[key]["distance"]
            ):
                candidates[key] = candidate

    candidate_list = list(candidates.values())

    if use_mmr:

        selected = apply_mmr(
            candidate_list,
            query_vectors,
            max_results=max_results
        )

    else:

        selected = sorted(
            candidate_list,
            key=lambda item: item["distance"]
        )[:max_results]

        for item in selected:
            item["mmr_score"] = None

    if expand_window > 0:

        return expand_context(
            selected,
            window=expand_window
        )

    clean_results = []

    for item in selected:

        clean_item = {
            key: value
            for key, value in item.items()
            if key != "embedding"
        }

        clean_results.append(clean_item)

    return clean_results
# Add this function at the end of your existing backend/vector_store.py.

def delete_source_chunks(source_name):
    """Delete only the ChromaDB chunks belonging to one exact uploaded source."""
    if not isinstance(source_name, str) or not source_name.strip():
        raise ValueError("A valid document source is required.")

    source_name = source_name.strip()
    existing = collection.get(where={"source": source_name}, include=[])
    chunk_count = len(existing.get("ids", []))

    if chunk_count:
        collection.delete(where={"source": source_name})

    return chunk_count
