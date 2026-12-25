import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "documents.db"


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _now():
    return datetime.now(timezone.utc).isoformat()


def initialize_chat_history():
    """Create conversation storage and safely migrate the previous global history."""
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS chat_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        columns = {
            row["name"]
            for row in connection.execute("PRAGMA table_info(chat_messages)").fetchall()
        }
        if "conversation_id" not in columns:
            connection.execute("ALTER TABLE chat_messages ADD COLUMN conversation_id TEXT")

        old_messages = connection.execute(
            "SELECT COUNT(*) AS total FROM chat_messages WHERE conversation_id IS NULL"
        ).fetchone()["total"]

        if old_messages:
            timestamps = connection.execute("""
                SELECT MIN(created_at) AS first_at, MAX(created_at) AS last_at
                FROM chat_messages WHERE conversation_id IS NULL
            """).fetchone()
            conversation_id = str(uuid4())
            connection.execute("""
                INSERT INTO conversations (id, title, created_at, updated_at)
                VALUES (?, ?, ?, ?)
            """, (
                conversation_id,
                "Previous conversation",
                timestamps["first_at"] or _now(),
                timestamps["last_at"] or _now()
            ))
            connection.execute(
                "UPDATE chat_messages SET conversation_id = ? WHERE conversation_id IS NULL",
                (conversation_id,)
            )

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_chat_messages_conversation
            ON chat_messages(conversation_id, id)
        """)
    print("Conversation and chat history database initialized.")


def create_conversation(title="New conversation"):
    conversation_id = str(uuid4())
    now = _now()
    clean_title = (title or "New conversation").strip()[:80] or "New conversation"
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO conversations (id, title, created_at, updated_at)
            VALUES (?, ?, ?, ?)
        """, (conversation_id, clean_title, now, now))
    return get_conversation(conversation_id)


def get_conversation(conversation_id):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT id, title, created_at, updated_at FROM conversations WHERE id = ?",
            (conversation_id,)
        ).fetchone()
    return dict(row) if row else None


def get_latest_conversation_id():
    with get_connection() as connection:
        row = connection.execute(
            "SELECT id FROM conversations ORDER BY updated_at DESC LIMIT 1"
        ).fetchone()
    return row["id"] if row else None


def get_all_conversations():
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT c.id, c.title, c.created_at, c.updated_at,
                   COUNT(m.id) AS message_count
            FROM conversations c
            LEFT JOIN chat_messages m ON m.conversation_id = c.id
            GROUP BY c.id
            ORDER BY c.updated_at DESC
        """).fetchall()
    return [dict(row) for row in rows]


def rename_conversation(conversation_id, title):
    clean_title = (title or "").strip()
    if not clean_title:
        raise ValueError("Conversation title cannot be empty.")
    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?
        """, (clean_title[:80], _now(), conversation_id))
    return cursor.rowcount > 0


def delete_conversation(conversation_id):
    with get_connection() as connection:
        exists = connection.execute(
            "SELECT 1 FROM conversations WHERE id = ?", (conversation_id,)
        ).fetchone()
        if not exists:
            return False
        connection.execute(
            "DELETE FROM chat_messages WHERE conversation_id = ?", (conversation_id,)
        )
        connection.execute(
            "DELETE FROM conversations WHERE id = ?", (conversation_id,)
        )
    return True


def save_chat_exchange(question, answer, conversation_id):
    now = _now()
    with get_connection() as connection:
        conversation = connection.execute(
            "SELECT title FROM conversations WHERE id = ?", (conversation_id,)
        ).fetchone()
        if not conversation:
            raise ValueError("Conversation not found.")

        connection.execute("""
            INSERT INTO chat_messages (conversation_id, role, content, created_at)
            VALUES (?, ?, ?, ?)
        """, (conversation_id, "You", question, now))
        connection.execute("""
            INSERT INTO chat_messages (conversation_id, role, content, created_at)
            VALUES (?, ?, ?, ?)
        """, (conversation_id, "AI", answer, now))

        if conversation["title"] == "New conversation":
            title = " ".join(question.strip().split())[:55]
            if len(question.strip()) > 55:
                title += "…"
            title = title or "New conversation"
            connection.execute(
                "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                (title, now, conversation_id)
            )
        else:
            connection.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id)
            )


def get_chat_history(conversation_id=None):
    with get_connection() as connection:
        if conversation_id:
            rows = connection.execute("""
                SELECT id, conversation_id, role, content, created_at
                FROM chat_messages WHERE conversation_id = ? ORDER BY id ASC
            """, (conversation_id,)).fetchall()
        else:
            rows = connection.execute("""
                SELECT id, conversation_id, role, content, created_at
                FROM chat_messages ORDER BY id ASC
            """).fetchall()
    return [dict(row) for row in rows]
