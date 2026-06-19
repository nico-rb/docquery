# DocQuery

Internal research assistant for querying a curated corpus of SEC filings and getting grounded, citable answers.

---

## Problem

An analyst spends roughly half of their week on document intake: opening SEC filings, hunting for the relevant sections (risk factors, MD&A, business segments), copy-pasting passages, and comparing year over year. Only after that intake work can they produce original analysis.

That work is:

- Tedious but necessary (you can't analyze what you haven't read).
- Repetitive across analysts (several of them read the same Apple 10-K every January).
- The biggest bottleneck in analyst output.

Hiring more analysts doesn't fix it: the bottleneck scales linearly with coverage.

## Solution

An internal chatbot where any Driftwood analyst can:

- Ask in natural language about any filing in the curated corpus.
- Get a sourced answer that cites the specific filing and page.
- Use it from the browser, signing in with their Driftwood email and password (accounts are provisioned by an admin — see [Access & security](#access--security)).
- See their own past conversations.
- Trust the answer enough to base further analysis on it. For that, the bot must:
    - Never make up facts. If the answer isn't in the corpus, it says so explicitly.
    - Always cite. Every claim links to the source filing + page.
    - Show the underlying passage so the analyst can verify in one click.

---

## Access & security

DocQuery is a closed internal tool, not a public product. Two design decisions follow from that:

- **No public sign-up.** Self-registration is disabled in Supabase Auth. Accounts are provisioned by an administrator (email + password); analysts only ever sign in, never register. This keeps access limited to vetted Driftwood staff and removes a whole class of abuse (spam sign-ups, unverified users reaching the corpus).
- **Per-user isolation enforced in the database.** Each analyst can only read and write their own threads, messages, and citations. This is enforced with Postgres Row-Level Security (RLS) policies, not just in application code — a request carrying user A's JWT physically cannot return user B's rows. The curated corpus (documents and chunks) is never exposed to the browser; only the backend, using the service-role key, reads it during retrieval.

---

## Architecture

Two main paths: the live chat path that serves users, and the ingestion path that prepares filings for retrieval.

```mermaid
flowchart LR
    user[Analyst] --> browser[Browser<br/>React chat app]

    subgraph railway[Railway]
        frontend[Frontend service<br/>Vite build]
        backend[Backend service<br/>FastAPI + PydanticAI]
    end

    subgraph supabase[Supabase]
        auth[Auth<br/>email session]
        db[(Postgres<br/>chats, documents, chunks<br/>pgvector + full-text)]
    end

    openai[OpenAI<br/>LLM + embeddings]
    corpus[SEC filing corpus]
    ingestion[Ingestion pipeline<br/>download, parse, chunk, embed]

    frontend -->|serves app| browser
    browser -->|sign in| auth
    auth -->|JWT session| browser
    browser -->|chat request + JWT| backend
    backend -->|verify user| auth
    backend -->|retrieve passages<br/>persist chats + citations| db
    backend -->|generate grounded answer| openai
    backend -->|stream answer + citations| browser

    corpus --> ingestion
    ingestion -->|create embeddings| openai
    ingestion -->|store documents + chunks| db
```

---

## Configuration

Each service keeps a single settings module as its source of truth. The frontend uses `src/lib/env.ts` and the backend uses `app/config.py`.

### Frontend variables

- `VITE_API_BASE_URL`
- `VITE_SUPABASE_URL`
- `VITE_SUPABASE_ANON_KEY`

### Backend variables

- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`
- `SUPABASE_SERVICE_ROLE_KEY`
- `DATABASE_URL` (Alembic and direct Postgres access)
- `OPENAI_API_KEY`
- `ALLOWED_ORIGINS`
- embedding model name and dimensions

---

## Quick start

Prerequisites: [uv](https://docs.astral.sh/uv/), [pnpm](https://pnpm.io/), and a Supabase project.

### 1. Sample data

```bash
uv run data/download.py
```

### 2. Supabase

Create a hosted Supabase project and collect the credentials (Project URL, anon key, service-role key, direct connection string). Enable Email as the only auth provider, **disable public sign-ups**, and create the analyst accounts manually from the dashboard (Authentication → Users → "Create new user", with "Auto Confirm User" on).

### 3. Backend

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Schema migrations are managed with Alembic (SQLAlchemy models under `app/database/models/`). Use Supabase's direct/session connection string for Alembic, not the transaction pooler one.

### 4. Frontend

```bash
cd frontend
pnpm install
pnpm dev
```

---

## Stack

### Frontend

- Vite + React SPA + TypeScript
- React Router
- Tailwind CSS + shadcn/ui
- `@supabase/supabase-js` (browser auth)
- Vercel AI SDK (chat and streaming primitives)

### Backend

- Python 3.12+
- FastAPI + Uvicorn
- Pydantic v2 + pydantic-settings
- PydanticAI (typed LLM orchestration)
- OpenAI SDK (generation and embeddings)
- Supabase Python client
- SQLAlchemy + Alembic (schema and migrations)
- `pgvector` (semantic search) + Postgres full-text search (lexical search)
- `httpx`, `structlog`

Persistence: Supabase Auth (email login) + Supabase Postgres.

---

## Repository structure

```text
docquery/
├── backend/        # FastAPI + PydanticAI (retrieval, grounding, persistence)
├── frontend/       # Vite + React SPA
├── data/
└── README.md
```

---

## Deployment

Railway runs two services: the frontend (static Vite build served as a web app) and the backend (FastAPI on Uvicorn). The backend is stateless because all durable state (chunks, embeddings, full-text vectors, chats, and citations) lives in Supabase Postgres.
