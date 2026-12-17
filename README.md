# QueryAI

#live url : https://frontend-keshva.vercel.app/

**QueryAI** is a full-stack web chat application that lets users ask plain-English questions about a PostgreSQL database. Before generating SQL on ambiguous questions (for example, `"Who is our best customer?"`), its **Clarification Engine** pauses and offers clickable options mapped to real schema columns and values.

## Features

- **Clarification Engine**: Detects ambiguous metrics, timeframes, or filters and asks 2–4 concrete clarifying options before running SQL.
- **Dynamic Schema Introspection**: Reads tables, columns, primary/foreign keys, row counts, and low-cardinality column values from `information_schema` and displays them in the searchable Database Schema panel.
- **Generated SQL & Query Results**: Displays formatted SQL with line numbers, keyword highlighting, Copy / Re-run controls, CSV export, formatted tables, and automatic Recharts bar charts.
- **Single-Pass SQL Self-Repair**: If PostgreSQL returns a syntax or column error, the backend sends the error back to the LLM once to repair and re-validate the query.

## Project Structure

- `backend/` — Modular FastAPI service (`app/routes`, `app/services`, `app/db`, `app/llm`, `app/security`, `app/state`, `app/utils`, `tests/`)
- `frontend/` — React 18 + Vite UI with CSS Modules, Recharts, and `frontend/.env` support
- `scripts/test_flow.py` — End-to-end API flow verification script
- `scripts/evaluate.py` — Reproducible evaluation runner for `test_cases.json`

## Setup

1. Copy `.env.example` to `.env` in the repository root and fill in your credentials:
   ```env
   DATABASE_URL=postgresql://readonly_user:password@host:5432/dbname?sslmode=require
   GROQ_API_KEY=gsk_...
   # Optional for split-origin production hosting:
   # CORS_ORIGINS=https://your-frontend.example.com
   ```
   > Your PostgreSQL role should have `SELECT`-only privileges. Never commit `.env` or `frontend/.env`.

2. (Optional for split-origin deployments) Configure `frontend/.env` (from `frontend/.env.example`):
   ```env
   VITE_API_BASE_URL=https://your-backend.example.com
   ```
   Leave `VITE_API_BASE_URL=` empty when using Vite dev proxy or single-server production.

3. Install backend dependencies:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

4. Install frontend dependencies:
   ```bash
   cd frontend
   npm install
   ```

## Running the App

### Development Mode

Start the backend API (from `backend/`):
```bash
cd backend
python -m uvicorn app.main:app --reload
```

Start the frontend dev server (from `frontend/`):
```bash
cd frontend
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api/*` requests to `http://127.0.0.1:8000`.

### Production Deployment

#### Option 1: Single-Server (FastAPI serves `frontend/dist` at `/`)
1. Leave `VITE_API_BASE_URL=` empty in `frontend/.env`.
2. Build the frontend and run Uvicorn:
   ```bash
   cd frontend
   npm run build
   cd ../backend
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers
   ```
3. Health probe endpoint: `GET /api/health` → `{"status": "ok"}`.

#### Option 2: Separate Frontend & Backend Hosts
1. Set `VITE_API_BASE_URL=https://your-backend.example.com` in `frontend/.env` before running `npm run build` in `frontend/`.
2. Set `CORS_ORIGINS=https://your-frontend.example.com` in root `.env` on the backend host.
3. Start the backend with `uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers`.

## Example Questions

- `"Who is our best customer?"` (triggers clarification options)
- `"Top 5 products"`
- `"Orders by status"`
- `"Revenue by city"`

## Testing

Run backend unit tests:
```bash
cd backend
pytest -v
```

Run the end-to-end flow check (with the backend server running on `http://127.0.0.1:8000`):
```bash
python scripts/test_flow.py
```

## Security Design

LLM-generated SQL and user messages are treated as untrusted input and defended in depth:

1. **Read-Only Database Role & Transaction**: Connects via SSL using a `SELECT`-only `DATABASE_URL` and executes every query inside `SET TRANSACTION READ ONLY` with `SET LOCAL statement_timeout = 8000` (8s) and `conn.rollback()` in `finally`.
2. **SQL AST Validation (`sqlglot`)**:
   - `comment_stripper` removes `--` and `/* ... */` comments (preserving string literals) before parsing.
   - `statement_checker` enforces a single top-level `SELECT` (or CTE `WITH ... SELECT`).
   - `forbidden_nodes` walks the entire AST (including CTEs and subqueries) to reject `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `TRUNCATE`, `GRANT`, `COPY`, `SET`, `CALL`, `DO`, `SELECT ... INTO`, and `FOR UPDATE`.
   - `table_allowlist` permits only discovered `public` user tables (and local CTE aliases), rejecting `pg_*`, `information_schema`, `pg_catalog`, other schemas, and unknown tables.
   - `function_blocklist` rejects `pg_sleep`, `pg_read_file`, `pg_ls_dir`, `dblink*`, `lo_*`, `set_config`, `current_setting`, `pg_terminate_backend`, `pg_user`, and similar administrative functions.
   - `column_blocklist` blocks any configured restricted columns (`BLOCKED_COLUMNS`).
   - `limit_enforcer` injects `LIMIT 100` if omitted and caps any larger or non-literal limit at `100`.
3. **Abuse & Secret Protection**: Input length is capped at 500 characters (`input_sanitizer`), requests are rate-limited to 20/min per IP (`rate_limiter`), CORS allows only configured origins (`CORS_ORIGINS`), internal exceptions are mapped to generic messages (`error_handler`), and `queries.log` records audit events without credentials.
