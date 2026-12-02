import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation
    ON messages(conversation_id, id);

CREATE TABLE IF NOT EXISTS memories (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    fact TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);
"""


class MemoryRepository:
    """Única capa que habla con SQLite. Cada operación abre y cierra su propia conexión."""

    def __init__(self, db_path: str):
        self.db_path = str(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as conn, conn:
            conn.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=5)
        # SQLite no aplica las claves foráneas (ni el ON DELETE CASCADE) si no se activan
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    # ---------- conversaciones ----------

    def create_conversation(self) -> str:
        conversation_id = str(uuid4())
        with closing(self._connect()) as conn, conn:
            conn.execute("INSERT INTO conversations(id) VALUES (?)", (conversation_id,))
        return conversation_id

    def conversation_exists(self, conversation_id: str) -> bool:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT 1 FROM conversations WHERE id = ?", (conversation_id,)
            ).fetchone()
        return row is not None

    def list_conversations(self) -> list[dict[str, str]]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT id, created_at FROM conversations ORDER BY created_at DESC, id"
            ).fetchall()
        return [{"conversation_id": r[0], "created_at": r[1]} for r in rows]

    def delete_conversation(self, conversation_id: str) -> bool:
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        return cursor.rowcount > 0

    # ---------- mensajes ----------

    def list_messages(self, conversation_id: str, limit: int | None = None) -> list[dict[str, str]]:
        """Devuelve los mensajes en orden cronológico; con `limit`, solo los últimos N."""
        with closing(self._connect()) as conn:
            rows = conn.execute(
                """
                SELECT role, content FROM messages
                WHERE conversation_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (conversation_id, -1 if limit is None else limit),
            ).fetchall()
        return [{"role": r[0], "content": r[1]} for r in reversed(rows)]

    def save_turn(self, conversation_id: str, question: str, answer: str) -> None:
        # Pregunta y respuesta en UNA transacción: o se guardan las dos o ninguna
        with closing(self._connect()) as conn, conn:
            conn.executemany(
                "INSERT INTO messages(conversation_id, role, content) VALUES (?, ?, ?)",
                [
                    (conversation_id, "user", question),
                    (conversation_id, "assistant", answer),
                ],
            )

    # ---------- memorias explícitas ----------

    def list_memories(self, conversation_id: str) -> list[dict[str, str]]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT id, fact FROM memories WHERE conversation_id = ? ORDER BY rowid",
                (conversation_id,),
            ).fetchall()
        return [{"memory_id": r[0], "fact": r[1]} for r in rows]

    def add_memory(self, conversation_id: str, fact: str) -> dict[str, str]:
        memory_id = str(uuid4())
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "INSERT INTO memories(id, conversation_id, fact) VALUES (?, ?, ?)",
                (memory_id, conversation_id, fact),
            )
        return {"memory_id": memory_id, "fact": fact}

    def delete_memory(self, conversation_id: str, memory_id: str) -> bool:
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute(
                "DELETE FROM memories WHERE conversation_id = ? AND id = ?",
                (conversation_id, memory_id),
            )
        return cursor.rowcount > 0
