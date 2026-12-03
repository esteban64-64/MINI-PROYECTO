# ============================================================================
# CAPA: Repositorio / persistencia (Módulo IV)
# Es el ÚNICO archivo que escribe SQL. Guarda todo en data/conversations.db,
# por eso los datos sobreviven a un reinicio del servidor (P07).
# ============================================================================
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

# Las 3 tablas. "IF NOT EXISTS" → si ya existen (servidor reiniciado), no se borran.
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
        # Crea la carpeta data/ si no existe (por eso apareció en P02)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        # Crea las tablas la primera vez. "with conn" confirma (commit) al terminar.
        with closing(self._connect()) as conn, conn:
            conn.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        # timeout=5: si otra petición está escribiendo, espera hasta 5 s en vez de fallar
        conn = sqlite3.connect(self.db_path, timeout=5)
        # SQLite no aplica las claves foráneas (ni el ON DELETE CASCADE) si no se activan
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    # ---------- conversaciones ----------

    def create_conversation(self) -> str:
        """P02: genera un UUID aleatorio y lo inserta."""
        conversation_id = str(uuid4())
        with closing(self._connect()) as conn, conn:
            conn.execute("INSERT INTO conversations(id) VALUES (?)", (conversation_id,))
        return conversation_id

    def conversation_exists(self, conversation_id: str) -> bool:
        """Paso 1 del flujo: ¿existe ese UUID? (False → 404 en P13)."""
        with closing(self._connect()) as conn:
            # "?" = parámetro seguro: evita inyección SQL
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
        """Borra la conversación; por el CASCADE se borran sus mensajes y memorias."""
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        return cursor.rowcount > 0

    # ---------- mensajes ----------

    def list_messages(self, conversation_id: str, limit: int | None = None) -> list[dict[str, str]]:
        """Devuelve los mensajes en orden cronológico; con `limit`, solo los últimos N."""
        with closing(self._connect()) as conn:
            # Se piden del más nuevo al más viejo (DESC) para quedarse con los últimos N...
            rows = conn.execute(
                """
                SELECT role, content FROM messages
                WHERE conversation_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (conversation_id, -1 if limit is None else limit),  # -1 = sin límite
            ).fetchall()
        # ...y luego se invierten (reversed) para dejarlos en orden cronológico (P06)
        return [{"role": r[0], "content": r[1]} for r in reversed(rows)]

    def save_turn(self, conversation_id: str, question: str, answer: str) -> None:
        """Paso final del flujo: guarda pregunta + respuesta."""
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
        """P10: memorias de UNA conversación (por eso B no ve las de A)."""
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT id, fact FROM memories WHERE conversation_id = ? ORDER BY rowid",
                (conversation_id,),
            ).fetchall()
        return [{"memory_id": r[0], "fact": r[1]} for r in rows]

    def add_memory(self, conversation_id: str, fact: str) -> dict[str, str]:
        """P09: guarda un hecho con su propio UUID (memory_id)."""
        memory_id = str(uuid4())
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "INSERT INTO memories(id, conversation_id, fact) VALUES (?, ?, ?)",
                (memory_id, conversation_id, fact),
            )
        return {"memory_id": memory_id, "fact": fact}

    def delete_memory(self, conversation_id: str, memory_id: str) -> bool:
        """P11: borra la memoria solo si pertenece a ESA conversación."""
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute(
                "DELETE FROM memories WHERE conversation_id = ? AND id = ?",
                (conversation_id, memory_id),
            )
        return cursor.rowcount > 0  # False → 404 "Memoria no encontrada"
