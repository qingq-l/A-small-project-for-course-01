# Stage D Docker Delivery Design

## Summary

Stage D packages the current sales-analysis workspace into a demo-first Docker delivery flow built around `docker compose`. The target is not production orchestration. The target is a repeatable classroom/demo environment where frontend, backend, and PostgreSQL can start together with minimal manual setup while preserving the Stage C memory architecture.

## Why This Stage Exists

Stage C proved that:

- the history-memory path can run on PostgreSQL + pgvector
- the main business path can remain lightweight
- the project now has a clear split between the primary app database behavior and the memory backend behavior

The next limiting factor is not feature behavior but environment stability. The current local setup depends on:

- local Python and Node environments
- local `.env` files
- manual backend/frontend startup
- a locally prepared PostgreSQL runtime for pgvector

That is workable during development, but it is fragile for classroom demos and handoff. Stage D exists to reduce that fragility.

## Current State

The current repository state shows:

- no existing `Dockerfile`
- no existing `docker-compose.yml`
- frontend uses Vite + Vue 3
- backend uses FastAPI + SQLAlchemy
- Stage C introduced PostgreSQL + pgvector for memory retrieval while keeping the business path lightweight
- the current machine does not have a callable `docker` binary on PATH, so implementation can prepare the delivery artifacts but local container verification may require Docker Desktop to be installed before final runtime proof

This means Stage D is a packaging and delivery stage, not a product-behavior redesign stage.

## Chosen Approach

Use a **demo-first Docker Compose** design:

- one frontend container
- one backend container
- one PostgreSQL container
- one compose entrypoint for startup
- one environment template for Docker mode

This is the recommended path because it directly serves the course-demo objective while keeping scope controlled.

## Alternatives Considered

### Alternative A: Production-leaning containerization

Use multi-stage builds, reverse proxy, stricter runtime hardening, and more formal initialization.

Why not chosen now:

- adds delivery polish that the project does not yet need
- increases Stage D debugging surface
- weakens the “quickly reproducible demo environment” priority

### Alternative B: Partial containerization

Containerize frontend and backend only, while leaving PostgreSQL outside Docker.

Why not chosen:

- fails the “one-command startup” goal
- keeps the most fragile dependency manual
- does not solve the Windows local PostgreSQL setup friction already seen in Stage C

### Alternative C: SQLite-only Docker delivery

Disable the PostgreSQL memory path in Docker and ship only the SQLite fallback.

Why not chosen:

- weakens the Stage C value proposition
- creates a mismatch between the documented architecture and the delivered demo stack

## In Scope

Stage D includes:

- containerizing frontend
- containerizing backend
- containerizing PostgreSQL for the memory backend
- providing a `docker-compose.yml` startup flow
- providing Docker-oriented environment variable documentation
- preserving the Stage C memory backend split in Docker mode
- documenting how demo data and persisted database state behave in containers
- documenting fallback expectations if Docker is unavailable locally

## Out of Scope

Stage D does not include:

- Kubernetes
- CI/CD pipeline automation
- reverse proxy or domain routing
- production security hardening
- multi-container observability stack
- redesigning current frontend/backend behavior
- full migration of all business data to PostgreSQL

## Architecture

### 1. Frontend Container

The frontend container should:

- install frontend dependencies
- build or serve the Vite app in a container-friendly way
- expose the demo UI on a stable host port
- point API traffic at the backend container instead of `localhost`

The main design requirement is predictability, not extreme optimization.

### 2. Backend Container

The backend container should:

- install Python dependencies from `requirements.txt`
- run the FastAPI application in container mode
- read app configuration from Docker-oriented environment variables
- connect to PostgreSQL for the memory backend
- preserve existing business behavior without changing user-facing APIs

### 3. PostgreSQL Container

The PostgreSQL container should:

- use an image that can support pgvector
- expose a stable internal service name for the backend
- persist data with a named volume
- allow Stage C memory initialization to succeed from inside the backend container

If the selected image does not ship pgvector by default, the delivery plan must include an explicit extension-install path instead of assuming it exists.

### 4. Compose as the Delivery Contract

`docker compose up` is the primary contract of this stage.

The compose file should define:

- service names
- port mappings
- dependency order
- environment variables
- persistent volumes

The compose layer is the “single command” story for demos and acceptance.

## Data and Configuration Strategy

### Business Data Path

Do not force a full business-database redesign during Stage D.

The business path should remain aligned with the current lightweight implementation. If the existing app still depends on local file-backed behavior for the business data path, Docker should mount or initialize that path explicitly rather than trying to redesign it in this stage.

### Memory Backend Path

Docker mode should default to:

- `MEMORY_BACKEND=pgvector`
- `MEMORY_DATABASE_URL` pointing at the PostgreSQL container

This keeps the Docker delivery aligned with the Stage C architecture and gives the project a coherent demo story.

### Environment Variables

Docker delivery should introduce a clear environment template for:

- backend app host/port
- frontend API target if needed
- PostgreSQL credentials and database name
- memory backend selection
- memory database URL

The Docker environment setup should be explicit, not implicit.

## Startup Flow

Expected flow:

1. PostgreSQL container starts
2. backend container starts with memory backend pointed at PostgreSQL
3. backend initializes database tables and the pgvector-backed memory path
4. frontend container starts and can call backend APIs

The system should tolerate normal service warm-up behavior. Compose dependencies alone are not enough proof of readiness, so backend startup should be designed with predictable retry or readiness expectations where needed.

## Demo Data Strategy

For Stage D, “demo-first” means:

- the delivered stack must be able to run without asking the presenter to manually reconstruct the whole dataset path during each demo
- default demo behavior should use the current project’s supported sample/demo data path
- database persistence should survive ordinary container restarts through volumes where that improves the demo experience

This stage should not invent a heavy data-loader subsystem unless the current app truly requires one.

## Error Handling

Expected failure cases:

1. Docker or Docker Compose missing locally
2. PostgreSQL container starts but pgvector extension unavailable
3. backend starts before database is usable
4. frontend starts but backend base URL is wrong
5. persisted volume contains stale state inconsistent with a new config

Handling expectations:

- documentation must call out Docker as a prerequisite
- extension/setup failures must be visible in logs
- service URLs must be explicit in compose/env configuration
- reset instructions should explain how to remove volumes when needed

## Testing Strategy

Stage D is complete only if evidence proves:

1. Docker artifacts are internally consistent
2. frontend and backend images build
3. compose can describe a full three-service startup
4. backend can reach PostgreSQL in container mode
5. the key demo flow remains available:
   - open frontend
   - call backend
   - run Agent chat flow
   - keep history memory path alive

## Verification Plan

The implementation plan should gather evidence for:

- frontend production build still passes
- backend compile/tests still pass outside Docker
- Docker image builds succeed
- `docker compose up` succeeds in an environment with Docker installed
- frontend page can reach the backend
- a history-memory path works in container mode

If the current machine still lacks Docker, the implementation may finish the artifacts first, but the final completion claim for Stage D still requires runtime verification on a machine where Docker is actually available.

## Files Expected To Change

- project-root `.dockerignore`
- project-root `docker-compose.yml`
- `frontend/Dockerfile`
- `backend/Dockerfile`
- possibly a backend startup helper script
- `backend/.env.example`
- `frontend/.env` or equivalent Docker-facing frontend config path if needed
- `docs/next-phase-goal.md`
- `docs/decisions.md`
- `docs/ai-collaboration-log.md`

## Risks and Mitigations

### Risk 1: Docker unavailable on the current machine

Mitigation:

- design and implement the delivery files now
- document Docker Desktop as a runtime prerequisite
- verify runtime on a Docker-capable environment before claiming final completion

### Risk 2: pgvector image/setup mismatch

Mitigation:

- choose the PostgreSQL image strategy early
- make extension initialization explicit
- verify backend startup against the containerized database

### Risk 3: Stage D grows into a full infrastructure rewrite

Mitigation:

- keep the scope tied to demo delivery
- avoid proxying, CI, orchestration, and unrelated hardening
- reuse the Stage C architecture instead of redesigning it

## Acceptance Criteria

Stage D should be considered complete only when all of these are true:

1. the project can be started with a compose-based flow using frontend, backend, and PostgreSQL containers
2. Docker mode preserves the Stage C history-memory architecture
3. the delivered documentation explains startup, shutdown, reset, and environment variables clearly
4. the main demo path works in container mode
5. the resulting delivery reduces dependence on ad hoc local environment setup
