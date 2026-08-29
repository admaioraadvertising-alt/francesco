# AMA Researcher

An AI research agent that researches businesses, markets, competitors, and
audiences, then produces a structured, source-backed research report for a
marketing strategist — built as the first agent of the future AMA Growth OS.

See `docs/` for the architecture plan, folder structure, database schema,
agent workflow, data models, and phased implementation plan.

## Quick start

```bash
# 1. Database (local dev)
docker compose up -d postgres

# 2. Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in OPENAI_API_KEY, DATABASE_URL, JWT_SECRET_KEY
PYTHONPATH=. python scripts/init_db.py
uvicorn app.main:app --reload

# 3. Frontend (new terminal)
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Then open http://localhost:3000, register an account, and click
**+ New Research Project**.

## What's required to actually run research

- `OPENAI_API_KEY` in `backend/.env` — without it, the app runs fine but any
  research run fails immediately with a clear "OPENAI_API_KEY is not
  configured" error rather than fabricating a report.
- A Postgres database (the included `docker-compose.yml`, or a Supabase
  connection string — same `DATABASE_URL` either way).

See `backend/.env.example` and `docs/IMPLEMENTATION_PLAN.md` for the full
list of configuration and what's deferred to a later phase.

## Repository layout

```
docs/       architecture, schema, agent workflow, data model, implementation plan
backend/    FastAPI + OpenAI Agents SDK + PostgreSQL
frontend/   Next.js dashboard, research form, report tabs, chat panel
```

## Testing

```bash
cd backend && PYTHONPATH=. pytest        # 48 tests, no OpenAI credentials required
cd frontend && npm run build              # type-checks and builds the UI
```
