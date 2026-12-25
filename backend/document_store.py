import sqlite3
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "documents.db"


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                document_id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                source_name TEXT NOT NULL UNIQUE,
                pages_processed INTEGER NOT NULL,
                chunks_created INTEGER NOT NULL,
                chunks_stored INTEGER NOT NULL,
                uploaded_at TEXT NOT NULL
            )
        """)
    print("Document history database initialized.")


def save_document(document_id, filename, source_name, pages_processed,
                  chunks_created, chunks_stored):
    uploaded_at = datetime.now(timezone.utc).isoformat()
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO documents (
                document_id, filename, source_name, pages_processed,
                chunks_created, chunks_stored, uploaded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (document_id, filename, source_name, pages_processed,
              chunks_created, chunks_stored, uploaded_at))


def get_all_documents():
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT document_id, filename, source_name, pages_processed,
                   chunks_created, chunks_stored, uploaded_at
            FROM documents ORDER BY uploaded_at DESC
        """).fetchall()
    return [dict(row) for row in rows]


def get_document_by_id(document_id):
    with get_connection() as connection:
        row = connection.execute("""
            SELECT document_id, filename, source_name, pages_processed,
                   chunks_created, chunks_stored, uploaded_at
            FROM documents WHERE document_id = ?
        """, (document_id,)).fetchone()
    return dict(row) if row else None


def delete_document_record(document_id):
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM documents WHERE document_id = ?", (document_id,)
        )
    return cursor.rowcount > 0


def sync_existing_documents(collection, upload_dir):
    """Recover existing uploaded documents into SQLite."""
    if not upload_dir.exists():
        return

    existing_records = collection.get(include=["metadatas"])
    grouped_documents = {}
    for metadata in existing_records.get("metadatas", []):
        if not metadata:
            continue
        source_name = metadata.get("source")
        if not source_name:
            continue
        grouped_documents.setdefault(source_name, {"chunks": 0, "pages": set()})
        grouped_documents[source_name]["chunks"] += 1
        page_number = metadata.get("page_number")
        if page_number is not None:
            grouped_documents[source_name]["pages"].add(page_number)

    recovered_count = 0
    for source_name, details in grouped_documents.items():
        saved_path = upload_dir / source_name
        if not saved_path.is_file() or Path(source_name).name != source_name:
            continue
        if "_" not in source_name:
            continue
        document_id, filename = source_name.split("_", 1)
        chunk_count = details["chunks"]
        page_count = len(details["pages"])
        with get_connection() as connection:
            cursor = connection.execute("""
                INSERT OR IGNORE INTO documents (
                    document_id, filename, source_name, pages_processed,
                    chunks_created, chunks_stored, uploaded_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (document_id, filename, source_name, page_count,
                  chunk_count, chunk_count,
                  datetime.fromtimestamp(
                      saved_path.stat().st_mtime, tz=timezone.utc
                  ).isoformat()))
            if cursor.rowcount > 0:
                recovered_count += 1
    print(f"Recovered {recovered_count} existing documents.")
