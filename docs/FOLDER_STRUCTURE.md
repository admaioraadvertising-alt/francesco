# Folder Structure

```
francesco/
├── docs/                           # planning docs (this set)
│   ├── ARCHITECTURE.md
│   ├── FOLDER_STRUCTURE.md
│   ├── DATABASE_SCHEMA.md
│   ├── AGENT_WORKFLOW.md
│   ├── DATA_MODELS.md
│   └── IMPLEMENTATION_PLAN.md
│
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app factory, routers, middleware
│   │   ├── config.py                # Settings (pydantic-settings, reads .env)
│   │   ├── logging_config.py        # structlog setup
│   │   │
│   │   ├── core/
│   │   │   ├── security.py          # password hashing, JWT encode/decode
│   │   │   ├── rate_limit.py        # slowapi limiter instance
│   │   │   └── exceptions.py        # domain exceptions + FastAPI handlers
│   │   │
│   │   ├── db/
│   │   │   ├── base.py              # SQLAlchemy declarative base
│   │   │   ├── session.py           # async engine/session factory
│   │   │   └── models.py            # ORM models (users, projects, reports, sources, events, messages)
│   │   │
│   │   ├── schemas/                 # Pydantic API/report schemas
│   │   │   ├── common.py            # Finding, Confidence, SourceRef enums/mixins
│   │   │   ├── research.py          # ResearchBrief, ResearchReport and all sub-sections
│   │   │   ├── project.py           # API request/response models for projects
│   │   │   ├── chat.py              # chat request/response models
│   │   │   └── auth.py              # auth request/response models
│   │   │
│   │   ├── agents/
│   │   │   ├── researcher_agent.py  # builds the AMA Researcher Agent (OpenAI Agents SDK)
│   │   │   ├── orchestrator.py      # STEP 1-8 workflow, progress-stage emission
│   │   │   ├── scoring.py           # AMA Research Score criteria + calculator
│   │   │   ├── search_provider.py   # pluggable web-search interface (+ OpenAI hosted impl)
│   │   │   └── tools/
│   │   │       ├── company_research.py
│   │   │       ├── competitor_research.py
│   │   │       ├── audience_research.py
│   │   │       ├── market_research.py
│   │   │       ├── offer_research.py
│   │   │       └── marketing_research.py
│   │   │
│   │   ├── services/
│   │   │   ├── research_service.py  # orchestrates a run, persists progress/report
│   │   │   ├── chat_service.py      # context-aware Q&A over a saved report
│   │   │   ├── file_processing.py   # extract text from pdf/docx/txt/md
│   │   │   ├── storage.py           # StorageBackend interface + LocalStorage impl
│   │   │   └── cost_tracking.py     # token usage -> USD cost estimate
│   │   │
│   │   └── api/
│   │       ├── deps.py              # DB session / current_user dependencies
│   │       └── routes/
│   │           ├── auth.py
│   │           ├── projects.py      # CRUD + start research + approve/request-more
│   │           ├── chat.py
│   │           └── files.py
│   │
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_schemas.py
│   │   ├── test_scoring.py
│   │   ├── test_file_processing.py
│   │   ├── test_search_provider.py
│   │   ├── test_orchestrator.py
│   │   ├── test_research_service.py
│   │   ├── test_api_projects.py
│   │   ├── test_api_auth.py
│   │   └── test_chat_service.py
│   │
│   ├── scripts/
│   │   └── init_db.py               # create tables (dev convenience; see Alembic note)
│   │
│   ├── requirements.txt
│   ├── pyproject.toml                # pytest/ruff config
│   ├── Dockerfile
│   ├── .env.example
│   └── README.md
│
├── frontend/
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── page.tsx                  # project list / "AMA Researcher" dashboard
│   │   ├── new/page.tsx              # New Research Project form
│   │   └── projects/[id]/page.tsx    # progress + tabs + chat panel
│   ├── components/
│   │   ├── ResearchForm.tsx
│   │   ├── ProgressStages.tsx
│   │   ├── ReportTabs.tsx
│   │   ├── ChatPanel.tsx
│   │   ├── ScoreCard.tsx
│   │   └── ApprovalBar.tsx
│   ├── lib/
│   │   ├── api.ts                    # typed fetch wrapper (server-side base URL)
│   │   └── types.ts                  # mirrors backend Pydantic schemas
│   ├── package.json
│   ├── tsconfig.json
│   ├── next.config.mjs
│   ├── tailwind.config.ts
│   └── .env.example
│
├── docker-compose.yml                 # postgres + backend for local dev
└── README.md
```

Rationale: `schemas/research.py` is the single source of truth for the
report shape. `agents/tools/*` map 1:1 onto the six research capabilities in
the brief. `services/*` contain everything that isn't "call the LLM" so it
stays unit-testable without hitting OpenAI.
