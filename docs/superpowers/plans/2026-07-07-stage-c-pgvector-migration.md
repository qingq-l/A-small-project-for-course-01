# Stage C pgvector Migration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Migrate the `history_recall` memory storage and retrieval path to PostgreSQL + pgvector while preserving a documented SQLite fallback and keeping the user-facing chat flow unchanged.

**Architecture:** Keep the current Stage B memory payload shaping and answer formatting logic, but split the storage backend behind a stable `memory_service` interface. Introduce a dedicated memory-backend selector, a SQLite fallback backend, and a PostgreSQL + pgvector backend that uses the same 128-dimensional local embedding function but delegates candidate retrieval to pgvector before applying the existing Stage B reranking logic.

**Tech Stack:** FastAPI, SQLAlchemy 2, PostgreSQL 16+, pgvector extension, `pgvector` Python package, `psycopg`, built-in `unittest`

## Global Constraints

- Only migrate the history-memory storage and retrieval path used by `history_recall`; do not move the main `sales_records` primary path to PostgreSQL in this stage.
- Preserve the public `memory_service.index_agent_reply(...)` and `memory_service.search_memories(...)` interface so `agent_service.py` and `chat_service.py` do not need user-facing behavior changes.
- Keep SQLite fallback available and documented through `MEMORY_BACKEND=sqlite`.
- Use the existing local `_embed_text()` 128-dimension embedding logic for both backends; do not add external embedding APIs in Stage C.
- Fail loudly if `MEMORY_BACKEND=pgvector` is selected but PostgreSQL connectivity, table initialization, or `CREATE EXTENSION vector` fails.
- Current evidence shows this machine has no `docker`, no `psql`, and no visible PostgreSQL installation in `C:\Program Files`; Stage C execution must therefore treat “a running PostgreSQL instance that allows `CREATE EXTENSION vector`” as an explicit environment precondition to verify the pgvector path.

---

### Task 1: Add memory-backend configuration and connection helpers

**Files:**
- Modify: `backend/requirements.txt`
- Modify: `backend/.env.example`
- Modify: `backend/app/config.py`
- Modify: `backend/app/database.py`
- Create: `backend/tests/test_memory_backend_config.py`

**Interfaces:**
- Consumes: existing `settings.DATABASE_URL`, `init_db()`, and current FastAPI lifespan startup
- Produces:
  - `settings.MEMORY_BACKEND: str`
  - `settings.MEMORY_DATABASE_URL: str`
  - `settings.MEMORY_VECTOR_DIM: int`
  - `get_memory_engine() -> Engine`
  - `get_memory_session_factory() -> sessionmaker`

- [ ] **Step 1: Write the failing config/backend-selection tests**

```python
import os
import unittest
from importlib import reload

import app.config as config_module
import app.database as database_module


class MemoryBackendConfigTests(unittest.TestCase):
    def test_memory_backend_defaults_to_sqlite(self):
        os.environ.pop("MEMORY_BACKEND", None)
        os.environ.pop("MEMORY_DATABASE_URL", None)
        reload(config_module)
        self.assertEqual(config_module.settings.MEMORY_BACKEND, "sqlite")
        self.assertTrue(config_module.settings.MEMORY_DATABASE_URL.startswith("sqlite:///"))

    def test_pgvector_backend_uses_independent_memory_url(self):
        os.environ["MEMORY_BACKEND"] = "pgvector"
        os.environ["MEMORY_DATABASE_URL"] = "postgresql+psycopg://postgres:postgres@127.0.0.1:5432/sales_memory"
        reload(config_module)
        reload(database_module)
        engine = database_module.get_memory_engine()
        self.assertIn("postgresql+psycopg://", str(engine.url))
```

- [ ] **Step 2: Run the focused config tests to confirm the current gaps**

Run: `python -m unittest tests.test_memory_backend_config -v`  
Expected: FAIL because the memory-backend settings and helper functions do not exist yet

- [ ] **Step 3: Add the new dependencies and settings**

```python
# backend/app/config.py
class Settings:
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./sales_data.db")
    MEMORY_BACKEND: str = os.getenv("MEMORY_BACKEND", "sqlite").strip().lower()
    MEMORY_DATABASE_URL: str = os.getenv("MEMORY_DATABASE_URL", "sqlite:///./memory_data.db")
    MEMORY_VECTOR_DIM: int = int(os.getenv("MEMORY_VECTOR_DIM", "128"))

    @property
    def memory_backend_is_pgvector(self) -> bool:
        return self.MEMORY_BACKEND == "pgvector"
```

```text
# backend/requirements.txt
fastapi==0.115.0
uvicorn[standard]==0.30.6
sqlalchemy==2.0.35
pandas==2.2.3
python-dotenv==1.0.1
python-multipart==0.0.12
openpyxl==3.1.5
psycopg[binary]==3.2.1
pgvector==0.3.5
```

```text
# backend/.env.example
DATABASE_URL=sqlite:///./sales_data.db
MEMORY_BACKEND=sqlite
MEMORY_DATABASE_URL=sqlite:///./memory_data.db
MEMORY_VECTOR_DIM=128
```

- [ ] **Step 4: Split the database helper so memory storage can use its own engine**

```python
# backend/app/database.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from .config import settings


def _create_engine(url: str):
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    return create_engine(url)


engine = _create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

_memory_engine = None
_memory_session_factory = None


def get_memory_engine():
    global _memory_engine
    if _memory_engine is None:
        _memory_engine = _create_engine(settings.MEMORY_DATABASE_URL)
    return _memory_engine


def get_memory_session_factory():
    global _memory_session_factory
    if _memory_session_factory is None:
        _memory_session_factory = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=get_memory_engine(),
        )
    return _memory_session_factory
```

- [ ] **Step 5: Re-run the config tests**

Run: `python -m unittest tests.test_memory_backend_config -v`  
Expected: PASS

### Task 2: Extract backend-agnostic memory shaping from storage details

**Files:**
- Modify: `backend/app/services/memory_service.py`
- Create: `backend/app/services/memory_backends.py`
- Test: `backend/tests/test_history_recall_stage_b.py`

**Interfaces:**
- Consumes: current payload/summary/keyword/focus helpers in `memory_service.py`
- Produces:
  - `build_memory_document(...) -> dict`
  - `rerank_memory_candidates(query: str, items: list[dict], limit: int) -> list[dict]`
  - `SQLiteMemoryStore.index_agent_reply(...)`
  - `SQLiteMemoryStore.search_memories(...)`

- [ ] **Step 1: Freeze Stage B behavior with the current sqlite tests**

Run: `python -m unittest tests.test_history_recall_stage_b -v`  
Expected: PASS before refactor

- [ ] **Step 2: Move backend-neutral shaping and scoring helpers behind explicit function boundaries**

```python
# backend/app/services/memory_backends.py
class BaseMemoryStore:
    def index_agent_reply(self, db, session_id, ai_message, reply):
        raise NotImplementedError

    def search_memories(self, db, query, limit=5):
        raise NotImplementedError


def build_memory_document(db, session_id, ai_message, reply) -> dict | None:
    ...


def rerank_memory_candidates(query: str, items: list[dict], limit: int = 5) -> list[dict]:
    ...
```

- [ ] **Step 3: Port the current SQLite implementation into `SQLiteMemoryStore` without behavior changes**

```python
class SQLiteMemoryStore(BaseMemoryStore):
    def index_agent_reply(self, db, session_id, ai_message, reply):
        document = build_memory_document(db, session_id, ai_message, reply)
        if not document:
            return None
        ...

    def search_memories(self, db, query, limit=5):
        rows = db.query(AnalysisMemory).order_by(AnalysisMemory.created_at.desc()).limit(80).all()
        ...
        return rerank_memory_candidates(query, parsed_rows, limit=limit)
```

- [ ] **Step 4: Make `memory_service.py` a thin selector over the active backend**

```python
# backend/app/services/memory_service.py
from ..config import settings
from .memory_backends import SQLiteMemoryStore

_sqlite_store = SQLiteMemoryStore()


def _get_store():
    return _sqlite_store


def index_agent_reply(db, session_id, ai_message, reply):
    return _get_store().index_agent_reply(db, session_id, ai_message, reply)


def search_memories(db, query, limit=5):
    return _get_store().search_memories(db, query, limit=limit)
```

- [ ] **Step 5: Re-run the Stage B sqlite tests to confirm the refactor stayed behavior-equivalent**

Run: `python -m unittest tests.test_history_recall_stage_b -v`  
Expected: PASS

### Task 3: Implement the PostgreSQL + pgvector memory backend

**Files:**
- Modify: `backend/app/models.py`
- Modify: `backend/app/services/memory_backends.py`
- Modify: `backend/app/services/memory_service.py`
- Create: `backend/tests/test_history_recall_pgvector.py`

**Interfaces:**
- Consumes: `build_memory_document(...)`, `rerank_memory_candidates(...)`, `get_memory_engine()`
- Produces:
  - `PgvectorMemoryStore`
  - `ensure_pgvector_schema()`
  - backend selection in `memory_service._get_store()`

- [ ] **Step 1: Write pgvector integration tests guarded by an explicit PostgreSQL DSN**

```python
import os
import unittest

from app.services import agent_service, memory_service


@unittest.skipUnless(os.getenv("MEMORY_TEST_DATABASE_URL"), "pgvector test database required")
class HistoryRecallPgvectorTests(unittest.TestCase):
    def test_pgvector_backend_indexes_and_recalls_memory(self):
        ...
        rows = memory_service.search_memories(self.db, "上次红色盒装口琴是怎么分析的", limit=3)
        self.assertGreaterEqual(len(rows), 1)
        self.assertIn("红色盒装口琴", rows[0]["products"])

    def test_run_agent_review_questions_still_work_under_pgvector(self):
        ...
        latest_reply = agent_service.run_agent(self.db, "上次红色盒装口琴是怎么分析的？")
        self.assertIn("关键观察", latest_reply["content"])
```

- [ ] **Step 2: Run the pgvector tests and confirm they fail before implementation**

Run: `python -m unittest tests.test_history_recall_pgvector -v`  
Expected: FAIL when `MEMORY_TEST_DATABASE_URL` is set to a live PostgreSQL database because the pgvector backend does not exist yet

- [ ] **Step 3: Introduce a PostgreSQL memory model that uses a real vector column**

```python
# backend/app/models.py
from pgvector.sqlalchemy import Vector


class PgAnalysisMemory(Base):
    __tablename__ = "analysis_memories_pg"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(Integer, nullable=False)
    message_id = Column(Integer, nullable=True)
    source_type = Column(String(50), default="agent_reply")
    title = Column(String(200), nullable=False)
    summary = Column(Text, nullable=False)
    content = Column(Text, nullable=False)
    keywords = Column(JSON, nullable=True)
    embedding = Column(Vector(128), nullable=False)
    created_at = Column(DateTime, default=datetime.now)
```

- [ ] **Step 4: Add schema initialization and candidate retrieval for pgvector**

```python
class PgvectorMemoryStore(BaseMemoryStore):
    def __init__(self, engine, vector_dim: int):
        self.engine = engine
        self.vector_dim = vector_dim

    def ensure_ready(self):
        with self.engine.begin() as conn:
            conn.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector")
        PgAnalysisMemory.__table__.create(bind=self.engine, checkfirst=True)

    def index_agent_reply(self, db, session_id, ai_message, reply):
        document = build_memory_document(db, session_id, ai_message, reply)
        if not document:
            return None
        row = PgAnalysisMemory(
            session_id=session_id,
            message_id=ai_message.id,
            title=document["title"],
            summary=document["summary"],
            content=document["content"],
            keywords=document["keywords"],
            embedding=document["embedding"],
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    def search_memories(self, db, query, limit=5):
        query_vector = _embed_text(query)
        rows = (
            db.query(PgAnalysisMemory)
            .order_by(PgAnalysisMemory.embedding.cosine_distance(query_vector))
            .limit(40)
            .all()
        )
        ...
        return rerank_memory_candidates(query, parsed_rows, limit=limit)
```

- [ ] **Step 5: Select the pgvector store when configured**

```python
# backend/app/services/memory_service.py
from ..config import settings
from ..database import get_memory_engine
from .memory_backends import PgvectorMemoryStore, SQLiteMemoryStore

_sqlite_store = SQLiteMemoryStore()
_pgvector_store = None


def _get_store():
    global _pgvector_store
    if settings.MEMORY_BACKEND == "pgvector":
        if _pgvector_store is None:
            _pgvector_store = PgvectorMemoryStore(get_memory_engine(), settings.MEMORY_VECTOR_DIM)
            _pgvector_store.ensure_ready()
        return _pgvector_store
    return _sqlite_store
```

- [ ] **Step 6: Re-run sqlite tests and pgvector tests**

Run: `python -m unittest tests.test_history_recall_stage_b -v`  
Expected: PASS

Run: `python -m unittest tests.test_history_recall_pgvector -v`  
Expected: PASS when `MEMORY_TEST_DATABASE_URL` points to a running PostgreSQL instance with permission to create the `vector` extension

### Task 4: Wire startup, document setup, and prove the migration

**Files:**
- Modify: `backend/app/main.py`
- Modify: `docs/next-phase-goal.md`
- Modify: `docs/decisions.md`
- Modify: `docs/ai-collaboration-log.md`

**Interfaces:**
- Consumes: configured memory backend and new pgvector store initializer
- Produces:
  - predictable startup initialization for pgvector mode
  - Stage C status updates and migration rationale docs

- [ ] **Step 1: Add startup initialization for the configured memory backend**

```python
# backend/app/main.py
from .services import memory_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    memory_service.initialize_memory_backend()
    yield
```

```python
# backend/app/services/memory_service.py
def initialize_memory_backend():
    store = _get_store()
    if hasattr(store, "ensure_ready"):
        store.ensure_ready()
```

- [ ] **Step 2: Run backend compile verification**

Run: `python -m compileall app`  
Expected: PASS

- [ ] **Step 3: Run full Stage C verification with explicit backend switching**

Run: `python -m unittest tests.test_memory_backend_config -v`  
Expected: PASS

Run: `python -m unittest tests.test_history_recall_stage_b -v`  
Expected: PASS

Run: `python -m unittest tests.test_history_recall_pgvector -v`  
Expected: PASS with `MEMORY_TEST_DATABASE_URL` set to a running PostgreSQL instance

- [ ] **Step 4: Update Stage C route and ADR records**

```markdown
## docs/next-phase-goal.md
- [x] `history_recall` 已可在 PostgreSQL + pgvector 后端下运行
- [x] SQLite 回退保留并可通过配置切换
- [x] 阶段 B 的三类跨会话复盘问题已在 pgvector 模式下验证通过
```

```markdown
## docs/decisions.md
## ADR-017: Stage C memory retrieval migrates to PostgreSQL + pgvector with SQLite fallback

### 决策
- 只迁移历史记忆检索层，不迁移主业务库
- PostgreSQL + pgvector 作为主链路
- SQLite 作为显式回退
```

- [ ] **Step 5: Append the collaboration-log evidence**

```markdown
## 2026-07-07 | 完成阶段 C：PostgreSQL + pgvector 迁移打通

- 需求：将 `history_recall` 从 SQLite 轻量向量检索迁移到 PostgreSQL + pgvector
- 方案：抽象 memory backend，保留 sqlite 回退，新增 pgvector 主链路
- 风险：本机缺少 `docker`、`psql` 和显式 PostgreSQL 安装，因此以 `MEMORY_TEST_DATABASE_URL` 作为验证前置条件
- 验证：`python -m unittest tests.test_memory_backend_config -v`、`python -m unittest tests.test_history_recall_stage_b -v`、`python -m unittest tests.test_history_recall_pgvector -v`
```

- [ ] **Step 6: Re-run a final focused smoke command in pgvector mode**

Run: `python -m unittest tests.test_history_recall_pgvector.HistoryRecallPgvectorTests.test_run_agent_review_questions_still_work_under_pgvector -v`  
Expected: PASS

## Self-Review

- Spec coverage: this plan covers backend abstraction, pgvector storage, sqlite fallback, startup wiring, documentation, and Stage B question-class verification.
- Placeholder scan: no `TBD`/`TODO` placeholders remain; the only explicit precondition is a live PostgreSQL instance with `vector` extension permission.
- Type consistency: `memory_service.index_agent_reply(...)` and `memory_service.search_memories(...)` remain the public interface across both backends, and the plan consistently uses `PgvectorMemoryStore`, `SQLiteMemoryStore`, and `initialize_memory_backend()`.
