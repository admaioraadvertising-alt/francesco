# AMA Researcher — Backend

FastAPI backend for the AMA Researcher agent. See `/docs` at the repo root
for architecture, schema, agent workflow and data model design docs.

## Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in OPENAI_API_KEY, DATABASE_URL, JWT_SECRET_KEY
```

Generate a JWT secret:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

## Database

Local Postgres via docker-compose (from the repo root):

```bash
docker compose up -d postgres
```

Then create tables (dev convenience — see `docs/DATABASE_SCHEMA.md` for the
Alembic migration note):

```bash
PYTHONPATH=. python scripts/init_db.py
```

## Run

```bash
uvicorn app.main:app --reload
```

- `GET /health` — liveness + whether `OPENAI_API_KEY` is configured.
- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`.

## Tests

```bash
PYTHONPATH=. pytest
```

Tests run against an in-memory/temp SQLite database and never call the real
OpenAI API (agent/search calls are mocked) — no credentials are required to
run the test suite.
