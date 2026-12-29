# Recall build tracker

`[x]` done and verified · `[ ]` to do

## Phase 0: Setup
- [x] 0.1 Monorepo folder structure
- [x] 0.2 FastAPI app, config, `/health`, one passing test, lint clean
- [ ] 0.3 Install Git, Python 3.12, Docker Desktop on your PC
- [ ] 0.4 Run the backend locally (README)
- [ ] 0.5 `docker compose up -d`, then `/health/db` returns ok
- [ ] 0.6 Create GitHub repo and push
- [ ] 0.7 CI passes on GitHub (workflow written, not yet run)

## Phase 1: Foundations
- [ ] 1.1 SQLAlchemy models: users, refresh_tokens, workspaces
- [ ] 1.2 Alembic setup and first migration
- [ ] 1.3 Password hashing and JWT access tokens
- [ ] 1.4 Register, login, refresh, logout
- [ ] 1.5 Workspace CRUD with ownership checks
- [ ] 1.6 Tests, including user A cannot reach user B's workspace

## Phase 2: Document ingestion
- [ ] 2.1 Upload validation and R2 storage
- [ ] 2.2 Extractors: PDF, DOCX, TXT, MD, CSV
- [ ] 2.3 Structure-aware chunking
- [ ] 2.4 Recoverable ingestion jobs and document status

## Phase 3: Knowledge storage
- [ ] 3.1 Embedding adapter and ChromaDB
- [ ] 3.2 Neo4j entity and relationship extraction with provenance
- [ ] 3.3 Delete and re-index cleanup

## Phase 4: Agent workflow
- [ ] 4.1 LangGraph state and planner
- [ ] 4.2 Vector and graph retrieval
- [ ] 4.3 Synthesis with citations
- [ ] 4.4 Verification with at most 2 retries

## Phase 5: Flutter app
- [ ] 5.1 Auth and workspaces
- [ ] 5.2 Documents, upload, status
- [ ] 5.3 Chat, history, citations
- [ ] 5.4 Basic graph view

## Phase 6: Testing and reliability
- [ ] 6.1 Evaluation set of 30–50 questions
- [ ] 6.2 Isolation, deletion and restart-recovery tests

## Phase 7: Deployment and CI/CD
- [ ] 7.1 Provider accounts and quota check
- [ ] 7.2 Deploy to Render with migrations and health check
- [ ] 7.3 Android and Windows releases, docs
