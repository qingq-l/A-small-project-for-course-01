# Stage C PostgreSQL + pgvector Migration Design

## Summary

Stage C upgrades the history-memory retrieval layer behind `history_recall` from the current SQLite-backed lightweight hash-vector implementation to a PostgreSQL + pgvector-backed implementation, while preserving a SQLite fallback path. The user-facing chat flow, dashboard flow, and `agent_service.py` tool contract stay unchanged. The migration targets only the memory storage and retrieval layer, not the full sales-data primary database path.

## Why This Stage Exists

Stage B already proved the product value of cross-session review:
- the agent can answer “上次怎么分析”
- the agent can compare recent recommendations
- the agent can retrieve similar decline cases

At this point, the limiting factor is no longer product behavior but storage quality and extensibility. The current local hash-vector approach is useful for demos, but it is only an approximation. Stage C upgrades the retrieval substrate so the project can credibly claim:

1. memory is stored in a production-style relational database
2. vector similarity is handled by pgvector instead of a homemade approximation
3. the user-visible `history_recall` capability remains stable across the migration

## Current State

The current implementation has these characteristics:

- `backend/app/services/memory_service.py` owns summary extraction, dedupe, keyword extraction, local embedding generation, and retrieval scoring in one file
- `AnalysisMemory.embedding` is currently stored as JSON in the existing SQLite-oriented ORM model
- `backend/app/database.py` exposes a single `DATABASE_URL` and creates one SQLAlchemy engine
- `agent_service.py` consumes `memory_service.search_memories()` and `memory_service.index_agent_reply()` without caring about the storage backend

This is good news for Stage C: the product-facing boundary already exists. What is missing is a dedicated storage abstraction and a PostgreSQL implementation behind it.

## Chosen Approach

Use a dual-backend design:

- `sqlite` remains available as a fallback memory backend
- `pgvector` becomes the preferred memory backend for Stage C
- backend selection happens through configuration, not through code edits

This is the recommended path because it preserves the project’s current demo stability while still allowing a real PostgreSQL + pgvector migration to be verified end to end.

## Alternatives Considered

### Alternative A: Pure PostgreSQL Cutover

Replace the SQLite memory implementation completely and require PostgreSQL + pgvector in every environment.

Why not chosen:
- a local environment issue with the extension or driver would block the whole feature
- this increases Stage C risk without improving the user-facing behavior

### Alternative B: Code-Only Preparation

Add config, interfaces, and docs now, but defer actual PostgreSQL execution.

Why not chosen:
- it weakens the “migration打通” claim
- the stage goal specifically calls for proof that the new path actually runs

## In-Scope

Stage C includes:

- introducing a storage abstraction for analysis memory
- adding a PostgreSQL + pgvector memory implementation
- adding configuration for selecting the memory backend and memory database connection
- ensuring `history_recall` can use pgvector without user-facing interaction changes
- documenting setup, switching, fallback behavior, and migration rationale
- verifying the three Stage B review question classes under the pgvector backend

## Out of Scope

Stage C does not include:

- migrating the main sales-record storage from SQLite to PostgreSQL
- rewriting `agent_service.py` tool planning behavior
- introducing external embedding APIs
- introducing Docker delivery as a required part of this stage
- changing frontend interaction patterns

## Architecture

### 1. Stable Public Memory API

The rest of the backend should continue using:

- `index_agent_reply(db, session_id, ai_message, reply)`
- `search_memories(db, query, limit=5)`

These functions remain the stable public surface of `memory_service.py`.

### 2. Split the Memory Layer

The memory layer will be decomposed into three responsibilities:

1. **Shared memory shaping**
   - build structured payloads
   - build summaries
   - extract keywords
   - infer focus type
   - normalize and rerank retrieved rows

2. **SQLite memory backend**
   - preserve current behavior
   - continue storing `embedding` as JSON
   - continue using local cosine similarity on precomputed vectors

3. **pgvector memory backend**
   - store vectors in PostgreSQL using real pgvector columns
   - use vector distance operators for candidate retrieval
   - reuse existing Stage B keyword/focus reranking after initial candidate retrieval

### 3. Independent Memory Database Connection

Do not overload the existing primary business `DATABASE_URL` for this stage.

Instead add:

- `MEMORY_BACKEND=sqlite|pgvector`
- `MEMORY_DATABASE_URL=...`
- `MEMORY_VECTOR_DIM=128`

This keeps Stage C tightly focused on memory retrieval, avoids accidental coupling to the sales-data primary path, and makes rollback simpler.

## Data Model Design

### SQLite Fallback

The current `AnalysisMemory` ORM model can remain available for SQLite fallback mode with minimal changes.

### PostgreSQL Memory Table

Introduce a PostgreSQL-oriented memory table for the pgvector backend with the same logical fields:

- `id`
- `session_id`
- `message_id`
- `source_type`
- `title`
- `summary`
- `content`
- `keywords`
- `embedding`
- `created_at`

Key difference:

- `embedding` becomes a real `vector(128)` column in the PostgreSQL implementation

The logical payload contract stays aligned with Stage B so the rest of the system sees the same fields after retrieval:

- `query`
- `focus_type`
- `products`
- `categories`
- `observations`
- `recommendations`
- `chart_titles`
- `signals`
- `final_answer`

## Query Strategy

The retrieval path under pgvector should be:

1. embed the query using the same current local `_embed_text()` function so Stage C does not introduce external embedding dependencies
2. use pgvector distance ordering to fetch the top candidate memories from PostgreSQL
3. apply the existing Stage B reranking heuristics in Python:
   - keyword overlap
   - subject overlap
   - focus score
   - dedupe

This gives Stage C a clean product story:
- storage and vector retrieval moved to PostgreSQL + pgvector
- summary shaping and business-aware reranking remain stable

## Startup and Extension Handling

When the backend is configured for `MEMORY_BACKEND=pgvector`, startup or first use should ensure:

- the target database connection works
- `CREATE EXTENSION IF NOT EXISTS vector` succeeds
- the memory table exists

If any of these steps fail:

- the error should be explicit in logs and verification output
- fallback behavior must remain possible by switching `MEMORY_BACKEND=sqlite`

The system should not silently pretend to be using pgvector when initialization failed.

## Error Handling

### Expected Failure Cases

1. PostgreSQL reachable but `vector` extension unavailable
2. PostgreSQL driver missing
3. `MEMORY_DATABASE_URL` missing or malformed
4. pgvector backend selected but table initialization fails

### Behavior

- fail loudly for the pgvector backend path
- keep sqlite fallback documented and switchable
- do not automatically and invisibly downgrade from pgvector to sqlite inside the same run, because that weakens verification and makes debugging ambiguous

## Testing Strategy

Stage C is complete only if evidence proves:

1. **SQLite fallback still works**
   - existing Stage B tests still pass in sqlite mode

2. **pgvector backend can initialize**
   - extension creation succeeds
   - memory table exists

3. **pgvector backend can write and retrieve**
   - memory rows are indexed successfully
   - similarity search returns candidates

4. **Stage B product behavior still holds**
   - “上次这个商品是怎么分析的”
   - “最近几次对这个品类的建议是否一致”
   - “有没有类似的销量下滑案例”

5. **Documentation is usable**
   - setup steps are explicit
   - config switching is explicit
   - rationale for the upgrade is explicit

## Verification Plan

The implementation plan should prove all of the following with current-state evidence:

- backend compile passes
- sqlite-mode history recall tests pass
- pgvector-mode history recall tests pass
- PostgreSQL extension and memory-table initialization succeed
- the same review-question classes remain answerable through `run_agent()`

## Files Expected To Change

- `backend/requirements.txt`
- `backend/.env.example`
- `backend/app/config.py`
- `backend/app/database.py`
- `backend/app/models.py`
- `backend/app/services/memory_service.py`
- `backend/app/services/memory_backends.py`
- `backend/tests/test_history_recall_pgvector.py`
- `docs/next-phase-goal.md`
- `docs/decisions.md`
- `docs/ai-collaboration-log.md`

## Risks and Mitigations

### Risk 1: pgvector extension installation friction

Mitigation:
- keep sqlite fallback
- separate memory backend config from the main app database config
- treat extension failure as a visible Stage C blocker instead of hiding it

### Risk 2: schema coupling with existing SQLite model

Mitigation:
- keep the retrieval payload contract stable
- isolate backend-specific storage details behind the memory backend abstraction

### Risk 3: user-visible answer regressions after migration

Mitigation:
- reuse Stage B summary shaping and reranking
- verify the three Stage B review question classes under both backends

## Acceptance Criteria

Stage C should be considered complete only when all of these are true:

1. PostgreSQL + pgvector can act as the real storage and retrieval backend for `history_recall`
2. the user-facing interaction does not change
3. the three Stage B cross-session review question classes remain working under pgvector
4. sqlite fallback still exists and is explicitly documented
5. project docs clearly explain why the migration was introduced and how to configure it
