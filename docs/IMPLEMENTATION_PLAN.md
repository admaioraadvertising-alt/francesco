# Implementation Plan

Building in the phases requested. Each phase ends with: run it, test it,
fix errors, explain what was built, commit.

- **Phase 1 — Backend architecture**: FastAPI app skeleton, config via
  env vars, logging, DB models/session, exception handling, health check.
  No agent logic yet.
- **Phase 2 — Basic researcher agent**: OpenAI Agents SDK integration,
  the six tool functions (real web-search backed, graceful
  "insufficient evidence" when unconfigured/no results), search provider
  abstraction.
- **Phase 3 — Structured research output**: full `ResearchReport` Pydantic
  tree, orchestrator wiring STEP 1-8, AMA Research Score calculator with
  explicit criteria.
- **Phase 4 — Frontend**: Next.js dashboard, New Research Project form,
  progress stages, report tabs, score card, approval bar.
- **Phase 5 — Research project storage**: Postgres persistence for
  projects/runs/reports/sources/events, project list ("reopen a project,
  previous research loads").
- **Phase 6 — Chat with research**: chat endpoint + panel, retains project
  context, narrow re-tooling for "find more competitors" style commands
  instead of a full re-run.
- **Phase 7 — File uploads**: PDF/DOCX/TXT/MD extraction behind a
  `StorageBackend`/`FileExtractor` interface, wired into the brief context.
- **Phase 8 — Testing & polishing**: >=10 automated tests, README run
  instructions, `.env.example` files, final pass.

## What you (the user) need to provide

- An `OPENAI_API_KEY` with access to the Responses API (used for the
  Agents SDK + hosted web search tool). Without it the backend still runs,
  but any research run will fail fast with a clear error rather than
  silently faking results.
- A Postgres database — either run the included `docker-compose.yml`
  locally, or a Supabase project's Postgres connection string. Either way,
  set `DATABASE_URL`.
- A `JWT_SECRET_KEY` (any random string) for auth token signing —
  documented with a generation command in `.env.example`.
- Optional: a `TAVILY_API_KEY` (or similar) only if you want to swap out
  OpenAI's hosted web search for a dedicated search API — not required to
  run v1.
- Nothing is required for Google Drive yet; that's future work per the
  brief, and the storage/file-extraction interfaces are already shaped so
  it's an additive change (`app/services/storage.py` gets a
  `GoogleDriveStorage` implementation of the same interface).

## Explicitly deferred (documented, not hidden)

- Alembic migrations (v1 uses `create_all` via `scripts/init_db.py` — fine
  for a single-environment MVP; flagged in `DATABASE_SCHEMA.md`).
- Real-time streaming of agent progress (SSE/websockets) — v1 polls
  `GET /api/projects/{id}/status` every few seconds, which is simpler and
  sufficient for research runs that take on the order of a minute.
- Google Drive connector itself (interface exists, implementation doesn't).
- Multi-agent runner/handoffs beyond the single Researcher agent — the
  schema and module layout anticipate it (`docs/ARCHITECTURE.md` §4) but
  building the Growth Strategist etc. is out of scope for this task.
