# Stage D Docker Delivery Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a demo-first Docker / Docker Compose delivery flow that starts the frontend, backend, and PostgreSQL memory backend together with minimal manual setup.

**Architecture:** Keep the current Stage C split intact: the main business path remains lightweight and file-backed, while Docker mode defaults the history-memory backend to PostgreSQL + pgvector. The frontend stops depending on the Vite dev proxy by introducing an explicit API base abstraction, the backend gains retryable memory-backend initialization for container startup, and `docker-compose.yml` becomes the single-command delivery contract.

**Tech Stack:** Vue 3 + Vite, Axios, FastAPI, SQLAlchemy 2, PostgreSQL + pgvector, Docker, Docker Compose, Python `unittest`, Node built-in `assert`

## Global Constraints

- Use a demo-first delivery design; do not add reverse proxy, CI/CD, Kubernetes, or unrelated infrastructure in this stage.
- Docker mode must start exactly three app-facing services: `frontend`, `backend`, and `postgres`.
- Preserve the Stage C architecture: main business data remains lightweight; Docker mode sets `MEMORY_BACKEND=pgvector` and points memory retrieval at PostgreSQL.
- Frontend container delivery must not rely on the Vite dev proxy to reach `/api`; the browser-visible app needs an explicit API base strategy that still works after container packaging.
- Backend startup must tolerate ordinary PostgreSQL warm-up behavior instead of assuming the database is instantly ready.
- Current evidence on this machine shows `docker` is not installed on PATH, so code and docs can be implemented here, but final runtime proof still requires a Docker-capable environment before Stage D can be claimed complete.

---

### Task 1: Make the frontend Docker-friendly by introducing explicit API base handling

**Files:**
- Create: `frontend/src/utils/api.js`
- Create: `frontend/scripts/test-api-config.mjs`
- Modify: `frontend/src/main.js`
- Modify: `frontend/src/views/ChatAnalysisView.vue`
- Create: `frontend/Dockerfile`

**Interfaces:**
- Consumes: existing global `axios` usage in frontend views and the current WebSocket stream path in `ChatAnalysisView.vue`
- Produces:
  - `resolveApiBase(rawBase: string | undefined): string`
  - `buildStreamUrl(rawBase: string | undefined, browserOrigin: string): string`
  - `configureAxiosBaseURL(rawBase: string | undefined): string`

- [ ] **Step 1: Write the failing frontend API-config smoke test**

```javascript
// frontend/scripts/test-api-config.mjs
import assert from 'node:assert/strict'
import { buildStreamUrl, configureAxiosBaseURL, resolveApiBase } from '../src/utils/api.js'

assert.equal(resolveApiBase(undefined), '')
assert.equal(resolveApiBase('http://localhost:8000/'), 'http://localhost:8000')
assert.equal(
  buildStreamUrl('http://localhost:8000', 'http://localhost:4173'),
  'ws://localhost:8000/api/chat/stream',
)
assert.equal(
  buildStreamUrl('https://demo.example.com', 'http://localhost:4173'),
  'wss://demo.example.com/api/chat/stream',
)
assert.equal(
  buildStreamUrl('', 'http://localhost:4173'),
  'ws://localhost:4173/api/chat/stream',
)
assert.equal(configureAxiosBaseURL('http://localhost:8000/'), 'http://localhost:8000')
```

- [ ] **Step 2: Run the smoke test to verify the current frontend still lacks the helper**

Run: `node frontend/scripts/test-api-config.mjs`  
Expected: FAIL with “Cannot find module '../src/utils/api.js'” or an equivalent import error

- [ ] **Step 3: Add the shared frontend API helper and wire it into app startup**

```javascript
// frontend/src/utils/api.js
import axios from 'axios'

export function resolveApiBase(rawBase) {
  return String(rawBase || '').trim().replace(/\/+$/, '')
}

export function buildStreamUrl(rawBase, browserOrigin) {
  const normalizedBase = resolveApiBase(rawBase)
  if (!normalizedBase) {
    const fallbackOrigin = String(browserOrigin || '').replace(/\/+$/, '')
    return `${fallbackOrigin.replace(/^http:/, 'ws:').replace(/^https:/, 'wss:')}/api/chat/stream`
  }

  return `${normalizedBase.replace(/^http:/, 'ws:').replace(/^https:/, 'wss:')}/api/chat/stream`
}

export function configureAxiosBaseURL(rawBase) {
  const normalizedBase = resolveApiBase(rawBase)
  axios.defaults.baseURL = normalizedBase || ''
  return normalizedBase
}
```

```javascript
// frontend/src/main.js
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import 'element-plus/theme-chalk/dark/css-vars.css'
import './style.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import App from './App.vue'
import { configureAxiosBaseURL } from './utils/api'

configureAxiosBaseURL(import.meta.env.VITE_API_BASE_URL)

const app = createApp(App)

for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

app.use(createPinia())
app.use(ElementPlus)
app.mount('#app')
```

- [ ] **Step 4: Replace the in-component WebSocket URL assembly and add the frontend container**

```javascript
// frontend/src/views/ChatAnalysisView.vue
import { buildStreamUrl } from '../utils/api'

const getWebSocketUrl = () => buildStreamUrl(import.meta.env.VITE_API_BASE_URL, window.location.origin)
```

```dockerfile
# frontend/Dockerfile
FROM node:20-alpine

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .

ARG VITE_API_BASE_URL=http://localhost:8000
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL

RUN npm run build

EXPOSE 4173

CMD ["npm", "run", "preview", "--", "--host", "0.0.0.0", "--port", "4173"]
```

- [ ] **Step 5: Re-run the frontend smoke test and production build**

Run: `node frontend/scripts/test-api-config.mjs`  
Expected: PASS

Run: `npm.cmd run build`  
Working directory: `frontend`  
Expected: PASS with a production build output in `frontend/dist`

- [ ] **Step 6: Commit the frontend Docker-prep work**

```bash
git add frontend/src/utils/api.js frontend/scripts/test-api-config.mjs frontend/src/main.js frontend/src/views/ChatAnalysisView.vue frontend/Dockerfile
git commit -m "feat: prepare frontend for docker delivery"
```

### Task 2: Make backend startup container-friendly and package the API service

**Files:**
- Create: `backend/tests/test_memory_backend_startup.py`
- Modify: `backend/app/config.py`
- Modify: `backend/app/services/memory_service.py`
- Modify: `backend/.env.example`
- Create: `backend/Dockerfile`

**Interfaces:**
- Consumes: current `memory_service.initialize_memory_backend()` startup hook from `backend/app/main.py`
- Produces:
  - `settings.MEMORY_INIT_MAX_ATTEMPTS: int`
  - `settings.MEMORY_INIT_RETRY_SECONDS: float`
  - `initialize_memory_backend(sleep_fn=time.sleep) -> None`

- [ ] **Step 1: Write the failing backend startup retry tests**

```python
# backend/tests/test_memory_backend_startup.py
import unittest
from unittest.mock import patch

from app.services import memory_service


class _FlakyStore:
    def __init__(self, failures_before_success):
        self.failures_before_success = failures_before_success
        self.calls = 0

    def ensure_ready(self):
        self.calls += 1
        if self.calls <= self.failures_before_success:
            raise RuntimeError("database not ready yet")


class MemoryBackendStartupTests(unittest.TestCase):
    def test_initialize_memory_backend_retries_until_ready(self):
        store = _FlakyStore(failures_before_success=2)
        sleeps = []

        with patch.object(memory_service, "_get_store", return_value=store), \
             patch.object(memory_service.settings, "MEMORY_INIT_MAX_ATTEMPTS", 3), \
             patch.object(memory_service.settings, "MEMORY_INIT_RETRY_SECONDS", 0.25):
            memory_service.initialize_memory_backend(sleep_fn=sleeps.append)

        self.assertEqual(store.calls, 3)
        self.assertEqual(sleeps, [0.25, 0.25])

    def test_initialize_memory_backend_raises_after_final_attempt(self):
        store = _FlakyStore(failures_before_success=5)
        sleeps = []

        with patch.object(memory_service, "_get_store", return_value=store), \
             patch.object(memory_service.settings, "MEMORY_INIT_MAX_ATTEMPTS", 2), \
             patch.object(memory_service.settings, "MEMORY_INIT_RETRY_SECONDS", 0.5):
            with self.assertRaisesRegex(RuntimeError, "database not ready yet"):
                memory_service.initialize_memory_backend(sleep_fn=sleeps.append)

        self.assertEqual(store.calls, 2)
        self.assertEqual(sleeps, [0.5])
```

- [ ] **Step 2: Run the retry tests to confirm the current startup hook is too thin**

Run: `python -m unittest tests.test_memory_backend_startup -v`  
Working directory: `backend`  
Expected: FAIL because `MEMORY_INIT_MAX_ATTEMPTS`, `MEMORY_INIT_RETRY_SECONDS`, and the retry loop do not exist yet

- [ ] **Step 3: Add retryable memory-backend initialization and Docker-facing backend env defaults**

```python
# backend/app/config.py
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    APP_PORT: int = int(os.getenv("APP_PORT", "8000"))
    APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./sales_data.db")
    MEMORY_BACKEND: str = os.getenv("MEMORY_BACKEND", "sqlite").strip().lower()
    MEMORY_DATABASE_URL: str = os.getenv("MEMORY_DATABASE_URL", "sqlite:///./memory_data.db")
    MEMORY_VECTOR_DIM: int = int(os.getenv("MEMORY_VECTOR_DIM", "128"))
    MEMORY_INIT_MAX_ATTEMPTS: int = int(os.getenv("MEMORY_INIT_MAX_ATTEMPTS", "1"))
    MEMORY_INIT_RETRY_SECONDS: float = float(os.getenv("MEMORY_INIT_RETRY_SECONDS", "2"))
    CORS_ORIGINS: list[str] = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_BASE_URL: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    DEEPSEEK_MODEL: str = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")
    DEEPSEEK_TIMEOUT: int = int(os.getenv("DEEPSEEK_TIMEOUT", "12"))

    @property
    def deepseek_enabled(self) -> bool:
        return bool(self.DEEPSEEK_API_KEY.strip())

    @property
    def memory_backend_is_pgvector(self) -> bool:
        return self.MEMORY_BACKEND == "pgvector"


settings = Settings()
```

```python
# backend/app/services/memory_service.py
import time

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


def initialize_memory_backend(sleep_fn=time.sleep):
    store = _get_store()
    if not hasattr(store, "ensure_ready"):
        return

    max_attempts = max(1, int(settings.MEMORY_INIT_MAX_ATTEMPTS))
    last_error = None
    for attempt in range(1, max_attempts + 1):
        try:
            store.ensure_ready()
            return
        except Exception as exc:
            last_error = exc
            if attempt == max_attempts:
                raise
            sleep_fn(float(settings.MEMORY_INIT_RETRY_SECONDS))

    raise last_error


def index_agent_reply(db, session_id: int, ai_message, reply: dict):
    return _get_store().index_agent_reply(db, session_id, ai_message, reply)


def search_memories(db, query: str, limit: int = 5):
    return _get_store().search_memories(db, query, limit=limit)
```

```text
# backend/.env.example
# App
APP_PORT=8000
APP_HOST=0.0.0.0

# Primary business database
DATABASE_URL=sqlite:///./sales_data.db

# History memory backend
MEMORY_BACKEND=sqlite
MEMORY_DATABASE_URL=sqlite:///./memory_data.db
MEMORY_VECTOR_DIM=128
MEMORY_INIT_MAX_ATTEMPTS=1
MEMORY_INIT_RETRY_SECONDS=2

# CORS
CORS_ORIGINS=http://localhost:5173

# Optional DeepSeek settings
DEEPSEEK_API_KEY=
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-flash
DEEPSEEK_TIMEOUT=12
```

- [ ] **Step 4: Add the backend container definition**

```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 5: Re-run the backend retry tests and existing Stage C safety checks**

Run: `python -m unittest tests.test_memory_backend_startup -v`  
Working directory: `backend`  
Expected: PASS

Run: `python -m unittest tests.test_memory_backend_config -v`  
Working directory: `backend`  
Expected: PASS

Run: `python -m unittest tests.test_history_recall_stage_b -v`  
Working directory: `backend`  
Expected: PASS

Run: `python -m compileall app`  
Working directory: `backend`  
Expected: PASS

- [ ] **Step 6: Commit the backend Docker-prep work**

```bash
git add backend/tests/test_memory_backend_startup.py backend/app/config.py backend/app/services/memory_service.py backend/.env.example backend/Dockerfile
git commit -m "feat: add backend docker startup readiness"
```

### Task 3: Define the Docker Compose contract and trim the Docker build context

**Files:**
- Create: `.dockerignore`
- Create: `docker-compose.yml`
- Create: `backend/tests/test_docker_delivery_contract.py`

**Interfaces:**
- Consumes: `frontend/Dockerfile`, `backend/Dockerfile`, Stage C environment variables
- Produces:
  - a compose stack with `frontend`, `backend`, and `postgres` services
  - a `postgres_data` volume
  - a `backend_data` volume for the SQLite business database file

- [ ] **Step 1: Write the failing Docker delivery contract test**

```python
# backend/tests/test_docker_delivery_contract.py
from pathlib import Path
import unittest


class DockerDeliveryContractTests(unittest.TestCase):
    def test_compose_defines_demo_stack(self):
        project_root = Path(__file__).resolve().parents[2]
        compose_path = project_root / "docker-compose.yml"
        self.assertTrue(compose_path.exists(), "docker-compose.yml should exist at the project root")

        compose_text = compose_path.read_text(encoding="utf-8")
        required_tokens = [
            "frontend:",
            "backend:",
            "postgres:",
            "pgvector/pgvector:pg16",
            "MEMORY_BACKEND=pgvector",
            "postgres_data:",
            "backend_data:",
            "VITE_API_BASE_URL=http://localhost:8000",
        ]

        for token in required_tokens:
            self.assertIn(token, compose_text)
```

- [ ] **Step 2: Run the contract test to confirm the Compose files do not exist yet**

Run: `python -m unittest tests.test_docker_delivery_contract -v`  
Working directory: `backend`  
Expected: FAIL because `docker-compose.yml` does not exist yet

- [ ] **Step 3: Add the Docker ignore rules and compose file**

```dockerignore
# .dockerignore
.git
.gitignore
.worktrees
frontend/node_modules
frontend/dist
backend/.venv
backend/__pycache__
backend/**/*.pyc
logs
outputs
.conda-envs
.conda-pkgs
gcm-diagnose.log
realdata
```

```yaml
# docker-compose.yml
services:
  postgres:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: sales_memory
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d sales_memory"]
      interval: 5s
      timeout: 5s
      retries: 10

  backend:
    build:
      context: ./backend
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      APP_HOST: 0.0.0.0
      APP_PORT: 8000
      DATABASE_URL: sqlite:////app/data/sales_data.db
      MEMORY_BACKEND: pgvector
      MEMORY_DATABASE_URL: postgresql+psycopg://postgres:postgres@postgres:5432/sales_memory
      MEMORY_VECTOR_DIM: "128"
      MEMORY_INIT_MAX_ATTEMPTS: "15"
      MEMORY_INIT_RETRY_SECONDS: "2"
      CORS_ORIGINS: http://localhost:4173,http://localhost:5173
    ports:
      - "8000:8000"
    volumes:
      - backend_data:/app/data

  frontend:
    build:
      context: ./frontend
      args:
        VITE_API_BASE_URL: http://localhost:8000
    depends_on:
      - backend
    ports:
      - "4173:4173"

volumes:
  postgres_data:
  backend_data:
```

- [ ] **Step 4: Re-run the contract test and, if Docker is available, render the normalized compose config**

Run: `python -m unittest tests.test_docker_delivery_contract -v`  
Working directory: `backend`  
Expected: PASS

Run: `docker compose config`  
Expected: normalized compose YAML printed to stdout on a Docker-capable machine; if `docker` is unavailable, stop runtime verification here and install Docker Desktop before claiming Stage D complete

- [ ] **Step 5: Commit the compose contract**

```bash
git add .dockerignore docker-compose.yml backend/tests/test_docker_delivery_contract.py
git commit -m "feat: add docker compose delivery stack"
```

### Task 4: Document the Docker delivery flow and perform runtime verification

**Files:**
- Create: `docs/docker-delivery.md`
- Create: `backend/tests/test_docker_delivery_docs.py`
- Modify: `docs/next-phase-goal.md`
- Modify: `docs/ai-collaboration-log.md`

**Interfaces:**
- Consumes: `docker-compose.yml`, backend/frontend container ports, Stage C memory backend configuration
- Produces:
  - a Docker delivery guide with startup/shutdown/reset instructions
  - Stage D status updates in project docs

- [ ] **Step 1: Write the failing Docker documentation contract test**

```python
# backend/tests/test_docker_delivery_docs.py
from pathlib import Path
import unittest


class DockerDeliveryDocsTests(unittest.TestCase):
    def test_docker_delivery_doc_exists_with_core_commands(self):
        project_root = Path(__file__).resolve().parents[2]
        doc_path = project_root / "docs" / "docker-delivery.md"
        self.assertTrue(doc_path.exists(), "docs/docker-delivery.md should exist")

        text = doc_path.read_text(encoding="utf-8")
        required_tokens = [
            "docker compose up --build",
            "docker compose down",
            "docker compose down -v",
            "http://localhost:4173",
            "http://localhost:8000/api/health",
            "MEMORY_BACKEND=pgvector",
        ]

        for token in required_tokens:
            self.assertIn(token, text)
```

- [ ] **Step 2: Run the docs contract test to confirm the delivery guide does not exist yet**

Run: `python -m unittest tests.test_docker_delivery_docs -v`  
Working directory: `backend`  
Expected: FAIL because `docs/docker-delivery.md` does not exist yet

- [ ] **Step 3: Write the delivery guide and update Stage D tracking docs**

```text
<!-- docs/docker-delivery.md -->
# Docker Delivery Guide

## Prerequisite

- Install Docker Desktop and confirm `docker compose version` works.

## Startup

docker compose up --build

Frontend:
- http://localhost:4173

Backend health:
- http://localhost:8000/api/health

## Stop

docker compose down

## Full reset

docker compose down -v

## Docker-mode notes

- Docker mode defaults `MEMORY_BACKEND=pgvector`.
- The PostgreSQL container stores memory-backend state in the `postgres_data` volume.
- The SQLite business database file is stored in the `backend_data` volume.
```

```markdown
<!-- docs/next-phase-goal.md append/update -->
## 11. 阶段 D 执行策略（2026-07-07）

- [x] 已确定采用演示优先的 Docker Compose 路线
- [ ] Docker 运行时验证待在具备 Docker Desktop 的环境中完成
```

```markdown
<!-- docs/ai-collaboration-log.md append/update -->
## 2026-07-07 | 进入阶段 D：Docker Compose 交付实施

- 需求：将阶段 C 成果固化为可复现的容器交付路径
- 方案：前端 + 后端 + PostgreSQL 三服务 compose 交付
- 限制：当前机器没有 `docker` 命令，运行时验证需在 Docker-capable 环境完成
```

- [ ] **Step 4: Re-run the docs contract test and, on a Docker-capable machine, perform runtime verification**

Run: `python -m unittest tests.test_docker_delivery_docs -v`  
Working directory: `backend`  
Expected: PASS

Run: `docker compose build`  
Expected: frontend and backend images build successfully on a Docker-capable machine

Run: `docker compose up -d`  
Expected: `frontend`, `backend`, and `postgres` containers start

Run: `Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/health'`  
Expected: `status = ok`

Run: `Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/data/status'`  
Expected: JSON response from the running backend

If `docker --version` fails on the current machine, stop after the file-level tests and docs updates. Do not mark Stage D complete until these runtime commands are executed successfully on a Docker-capable environment.

- [ ] **Step 5: Commit the delivery guide and verification bookkeeping**

```bash
git add docs/docker-delivery.md backend/tests/test_docker_delivery_docs.py docs/next-phase-goal.md docs/ai-collaboration-log.md
git commit -m "docs: add docker delivery guide"
```

## Self-Review

- Spec coverage: this plan covers frontend Docker-facing API handling, backend container startup readiness, the three-service compose stack, Docker delivery documentation, and the runtime verification gate from the approved Stage D spec.
- Placeholder scan: no `TBD`, `TODO`, “appropriate handling”, or cross-task placeholders remain; every task includes concrete files, code, commands, and expected outcomes.
- Type consistency: the plan consistently uses `resolveApiBase(...)`, `buildStreamUrl(...)`, `configureAxiosBaseURL(...)`, `initialize_memory_backend(sleep_fn=...)`, `MEMORY_INIT_MAX_ATTEMPTS`, and the `frontend` / `backend` / `postgres` compose service names defined earlier in the plan.
