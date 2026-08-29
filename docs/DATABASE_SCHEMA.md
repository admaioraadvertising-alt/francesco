# Database Schema

Postgres (works identically self-hosted or via Supabase's Postgres —
`DATABASE_URL` is the only thing that changes). Managed with SQLAlchemy 2.0
models; `scripts/init_db.py` creates tables for dev. For a real deployment,
swap in Alembic migrations generated from `app/db/models.py` (noted as a
follow-up in the implementation plan, not required for v1).

```
users
─────
id                 UUID PK
email              TEXT UNIQUE NOT NULL
hashed_password    TEXT NOT NULL
full_name          TEXT
created_at         TIMESTAMPTZ DEFAULT now()

research_projects
──────────────────
id                 UUID PK
owner_id           UUID FK -> users.id
company_name       TEXT NOT NULL
website            TEXT
industry           TEXT
location           TEXT
services           TEXT
target_audience    TEXT
business_goal      TEXT
notes              TEXT
status             TEXT NOT NULL   -- draft | researching | pending_review | approved | more_research_requested | failed
created_at         TIMESTAMPTZ DEFAULT now()
updated_at         TIMESTAMPTZ DEFAULT now()

uploaded_files
───────────────
id                 UUID PK
project_id         UUID FK -> research_projects.id
filename           TEXT NOT NULL
content_type       TEXT NOT NULL
size_bytes         INTEGER NOT NULL
storage_path       TEXT NOT NULL     -- local path today; provider key later
extracted_text     TEXT              -- cached extraction, used as agent context
source_provider    TEXT DEFAULT 'local'   -- 'local' | 'google_drive' (future)
created_at         TIMESTAMPTZ DEFAULT now()

research_runs
───────────────
id                 UUID PK
project_id         UUID FK -> research_projects.id
status             TEXT NOT NULL     -- running | completed | failed
current_stage      TEXT              -- Understanding Business | Researching Company | ... | Building Report
started_at         TIMESTAMPTZ
finished_at        TIMESTAMPTZ
model_used         TEXT
total_input_tokens INTEGER DEFAULT 0
total_output_tokens INTEGER DEFAULT 0
estimated_cost_usd NUMERIC(10,4) DEFAULT 0
error_message      TEXT

research_events
─────────────────      -- observability: one row per agent step / tool call
id                 UUID PK
run_id             UUID FK -> research_runs.id
event_type         TEXT NOT NULL   -- stage_change | tool_call | tool_result | error | token_usage
tool_name          TEXT
payload            JSONB
created_at         TIMESTAMPTZ DEFAULT now()

research_reports
───────────────────
id                 UUID PK
project_id         UUID FK -> research_projects.id
run_id             UUID FK -> research_runs.id
report_json        JSONB NOT NULL   -- full ResearchReport pydantic model, dumped
ama_score_json      JSONB            -- AMAResearchScore breakdown
status             TEXT NOT NULL    -- pending_review | approved | needs_more_research
created_at         TIMESTAMPTZ DEFAULT now()

sources
────────
id                 UUID PK
report_id          UUID FK -> research_reports.id
title              TEXT
url                TEXT
date_accessed      TIMESTAMPTZ
finding            TEXT             -- what this source was used to support

chat_messages
───────────────
id                 UUID PK
project_id         UUID FK -> research_projects.id
role               TEXT NOT NULL   -- user | assistant
content            TEXT NOT NULL
created_at         TIMESTAMPTZ DEFAULT now()
```

Notes:
- `report_json` stores the full `ResearchReport` so the API can return it
  verbatim without reassembling from relational tables; `sources` is also
  normalized (one row per source) so the UI's Sources tab and future
  cross-project analytics can query it directly.
- `research_events` is append-only and is the basis for the observability
  requirement (tool calls, token usage, errors, duration = `finished_at -
  started_at`).
- Every table a user can list is scoped by `owner_id` (via
  `research_projects.owner_id`), enforced in `api/deps.py`.
