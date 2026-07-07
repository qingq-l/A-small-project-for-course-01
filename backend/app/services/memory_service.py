from ..config import settings
from ..database import get_memory_engine, get_memory_session_factory
from .memory_backends import PgvectorMemoryStore, SQLiteMemoryStore


_sqlite_store = SQLiteMemoryStore()
_pgvector_store = None


def _get_store():
    global _pgvector_store
    if settings.MEMORY_BACKEND == "pgvector":
        if _pgvector_store is None:
            _pgvector_store = PgvectorMemoryStore(
                get_memory_engine(),
                get_memory_session_factory(),
            )
        return _pgvector_store
    return _sqlite_store


def initialize_memory_backend():
    store = _get_store()
    if hasattr(store, "ensure_ready"):
        store.ensure_ready()


def index_agent_reply(db, session_id: int, ai_message, reply: dict):
    return _get_store().index_agent_reply(db, session_id, ai_message, reply)


def search_memories(db, query: str, limit: int = 5):
    return _get_store().search_memories(db, query, limit=limit)
