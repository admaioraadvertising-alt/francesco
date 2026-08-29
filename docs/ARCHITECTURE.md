# AMA Researcher — Architecture Plan

## 1. Purpose

AMA Researcher is the first agent of the future **AMA Growth OS**. It takes a
company brief (form fields + optional uploaded documents), performs
multi-step research (company, competitors, audience, market, offer,
marketing channels), and returns a **structured, source-backed research
report** that a human strategist reviews and approves before it is ever
handed to a downstream agent.

Design principle for the whole system: **the Researcher never publishes
anything and never invents facts**. Every factual claim is either backed by
a retained source, or explicitly labeled as an inference/recommendation. If
evidence can't be found, the system says so ("Insufficient evidence
available.") instead of guessing.

## 2. High-level system

```
┌─────────────────┐        ┌───────────────────────────┐        ┌──────────────┐
│   Next.js UI     │  REST  │        FastAPI backend      │  SQL   │  PostgreSQL  │
│  (dashboard,     │◄──────►│  API → Services → Agents    │◄──────►│  (projects,  │
│  form, tabs,     │  JSON  │                             │        │  reports,    │
│  chat panel)     │        │  OpenAI Agents SDK          │        │  sources,    │
└─────────────────┘        │  (Researcher Agent + tools) │        │  messages)   │
                            └──────────┬──────────────────┘        └──────────────┘
                                       │
                                       ▼
                            ┌───────────────────────────┐
                            │  OpenAI API (Responses +   │
                            │  hosted Web Search tool)   │
                            └───────────────────────────┘
```

The backend is a normal FastAPI app. It does **not** stream the agent
straight to the browser; it runs research as a background job, persists
progress + the structured result to Postgres, and the UI polls (or later,
subscribes via SSE) for status. This keeps the agent orchestration fully
server-side (no API keys in the browser) and makes runs resumable/auditable.

## 3. Why these technology choices

| Concern | Choice | Why |
|---|---|---|
| Backend framework | FastAPI | Async, typed, first-class Pydantic support, easy to add routers per future agent |
| Structured output | Pydantic v2 | Enforced schema for the whole report; the same models are the "contract" other future agents will consume |
| Agent orchestration | OpenAI Agents SDK (`openai-agents`) | Native tool-calling, hosted `WebSearchTool` for grounded, cited web research, structured `output_type` support, and a `Runner` that's easy to unit-test by mocking |
| Search grounding | OpenAI hosted Web Search tool (Responses API), with a pluggable `SearchProvider` interface | Avoids fabricated sources — search results carry real URLs/citations. The provider interface means Tavily/Serper/Bing can be swapped in later without touching agent code |
| Database | PostgreSQL via SQLAlchemy 2.0 (async) | Relational structure fits projects → reports → sources/competitors/etc. Works identically self-hosted or on Supabase (Supabase IS Postgres) — `DATABASE_URL` alone decides which |
| Auth | JWT (python-jose) + bcrypt password hashing, `users` table | Minimal but real scaffold: register/login, `current_user` dependency, projects scoped by `owner_id`. Swappable for Supabase Auth later without changing the API contract |
| Rate limiting | `slowapi` (Redis-optional, in-memory default) | Applied to the research-trigger and chat endpoints, the expensive ones |
| File parsing | `pypdf`, `python-docx`, plain text/markdown readers behind a `FileExtractor` interface | Local disk storage for v1, but the `StorageBackend`/`FileExtractor` interfaces are provider-agnostic so Google Drive is a second implementation, not a rewrite |
| Frontend | Next.js (App Router) + TypeScript + Tailwind | Matches the "simple modern frontend" requirement; server components for the dashboard, client components for the live-updating progress/chat |
| Observability | Structured JSON logging (`structlog`) + a `research_events` table | Every agent step, tool call, token count and cost estimate is logged and persisted per project, so evals can query it later |

## 4. Modularity for the future Growth OS

Everything the Researcher produces is one Pydantic object: `ResearchReport`.
That object is:
1. Stored as JSONB in Postgres (`research_reports.report_json`).
2. Returned verbatim over the API (`GET /api/projects/{id}/report`).
3. The only thing a downstream agent (Growth Strategist, Offer Strategist,
   ...) would ever need to consume — no HTML scraping, no re-parsing.

The agent layer is split into:
- `app/agents/tools/*` — one file per research capability (company,
  competitor, audience, market, offer, marketing). Each exposes a
  `@function_tool` the agent can call, and a plain async function other code
  (or a future agent) can call directly without going through the LLM.
- `app/agents/researcher_agent.py` — builds the single `AMA Researcher`
  `Agent` from those tools plus a scoring step.
- `app/agents/orchestrator.py` — the workflow (STEP 1–8 in the brief),
  independent of any particular agent framework detail.

Adding a second agent later means adding `app/agents/growth_strategist/`
next to this one, plus a router — it doesn't touch the Researcher.

## 5. Research workflow → code mapping

| Brief step | Implementation |
|---|---|
| STEP 1 Understand request | `orchestrator.build_brief()` normalizes form fields + uploaded doc text into a `ResearchBrief` |
| STEP 2 Analyse supplied info/docs | `file_processing` extracts text; `orchestrator` folds it into the brief context |
| STEP 3 Research plan | `orchestrator.plan()` — deterministic checklist of which tools to run based on the brief (e.g. skip competitor research only if explicitly scoped out) |
| STEP 4/5 Search & gather evidence | Agent tool calls (`web_search`, per-topic tools) — each result becomes a `Source` |
| STEP 6 Cross-check | `orchestrator.cross_check()` flags claims backed by only one source as lower confidence |
| STEP 7 FACT/INFERENCE/RECOMMENDATION | Every finding is a `Finding{ statement, kind: fact|inference|recommendation, confidence, sources[] }` |
| STEP 8 Final report | Agent's final structured output, validated against `ResearchReport` |

## 6. Security & safety boundaries

- All OpenAI calls happen server-side only; the frontend never sees
  `OPENAI_API_KEY`.
- Uploaded files are validated by extension **and** sniffed content-type,
  size-capped (`MAX_UPLOAD_MB`), and stored outside the web root.
- The agent's tools can only *read* the web (search + fetch); nothing in
  the system posts, emails, or publishes anywhere.
- A research report always starts `status=pending_review`. Only an
  authenticated user action (`Approve Research`) moves it to `approved`.
  `Request More Research` re-opens the project for another run, keeping
  history.

## 7. What requires external credentials (see `.env.example`)

- `OPENAI_API_KEY` — required. Used for the Agents SDK + hosted web search.
- `DATABASE_URL` — required. Point it at a local Postgres, or a Supabase
  connection string — identical code path either way.
- `JWT_SECRET_KEY` — required for auth token signing.
- Optional: `SEARCH_PROVIDER` + provider API key (e.g. `TAVILY_API_KEY`) if
  you want a non-OpenAI search backend instead of the hosted tool.
- Optional (future): Google Drive OAuth client credentials — not required
  for v1, the file-processing layer is already shaped for it (see
  `docs/IMPLEMENTATION_PLAN.md` §Future Architecture).
