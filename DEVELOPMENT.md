<a id="readme-top"></a>

# FreightIQ Developer Guide

Local engineering setup, SQLite WAL cache management, snapshot seeding, SARIMAX model training (`train.py`), diagram generation, and verification suites for **FreightIQ** (`SIH_Freight-Forecasting`).

<details open>
<summary><b>📑 Table of Contents</b></summary>

- [Local Environment Setup](#local-environment-setup)
  - [Toolchain and Runtime Versions](#toolchain-and-runtime-versions)
  - [Environment Configuration](#environment-configuration)
  - [Python Backend Setup](#python-backend-setup)
  - [React Frontend and Unified Dev Server](#react-frontend-and-unified-dev-server)
- [Database Schema and Snapshot Seeding](#database-schema-and-snapshot-seeding)
  - [SQLite WAL Cache](#sqlite-wal-cache)
  - [Cold-Boot Seeding and Refresh Scripts](#cold-boot-seeding-and-refresh-scripts)
- [Training Forecasting Models](#training-forecasting-models)
- [Testing, Linting and Diagram Generation](#testing-linting-and-diagram-generation)

</details>

<br>

## Local Environment Setup

### Toolchain and Runtime Versions

> [!IMPORTANT]
> Backend dependencies target **CPython >=3.11,<3.15** and are locked with `uv` (`backend/pyproject.toml` and `backend/uv.lock`).

- **Node.js**: `v22+` with `npm`.
- **Frontend Tooling**: TypeScript `7.0` (`tsc -b`), Vite `8.4`, `oxlint 1.97`, `oxfmt 0.82`, and Vitest `5.1`.
- **Backend Tooling**: FastAPI `0.168`, Pydantic `2.14`, `ruff 0.17`, `pyrefly`, and `pytest 9.2`.

### Environment Configuration

Copy `.env.example` to `.env` at the repository root:

```bash
cp .env.example .env
```

```ini
VITE_API_BASE=http://localhost:8000
```

When `VITE_API_BASE` is unset or the backend is stopped, the React dashboard falls back to deterministic local data (`src/lib/fallbacks.ts`) after an 8-second `AbortController` timeout and displays an offline indicator in `ConnectionBadge`.

### Python Backend Setup

```bash
cd backend
uv sync --frozen --group dev
```

Or using `venv` + `pip`:

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux / macOS:      source .venv/bin/activate
source .venv/bin/activate
pip install -r requirements-dev.txt
```

### React Frontend and Unified Dev Server

```bash
npm install
npm run dev          # Starts FastAPI (:8000) + Vite (:5173) cleanly
npm run stop         # Stops all running FreightIQ dev processes
docker compose up --build   # Optional containerized Nginx + FastAPI stack
```

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Database Schema and Snapshot Seeding

### SQLite WAL Cache

`backend/data/cache.py` stores all market observations and adapter telemetry in `backend/data/cache.db` with Write-Ahead Logging (`PRAGMA journal_mode=WAL`). On connection initialization, `_migrate(conn)` inspects `PRAGMA table_info(source_status)` and idempotently adds `is_proxy`, `source_label`, and `notes`.

<details>
<summary><b>View SQLite Table Definitions (`observations`, `source_status`, &amp; `forecast_snapshots`)</b></summary>

```sql
CREATE TABLE IF NOT EXISTS observations (
    metric     TEXT NOT NULL,
    timestamp  TEXT NOT NULL,
    value      REAL NOT NULL,
    source     TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    PRIMARY KEY (metric, timestamp)
);

CREATE INDEX IF NOT EXISTS idx_observations_metric ON observations (metric, timestamp);

CREATE TABLE IF NOT EXISTS source_status (
    source       TEXT PRIMARY KEY,
    last_fetched TEXT,
    last_success TEXT,
    is_stale     INTEGER NOT NULL DEFAULT 1,
    error        TEXT,
    row_count    INTEGER NOT NULL DEFAULT 0,
    is_proxy     INTEGER NOT NULL DEFAULT 0,
    source_label TEXT,
    notes        TEXT
);

CREATE TABLE IF NOT EXISTS forecast_snapshots (
    vessel_class TEXT NOT NULL,
    origin_date  TEXT NOT NULL,
    target_date  TEXT NOT NULL,
    horizon_days INTEGER NOT NULL,
    predicted    REAL NOT NULL,
    p80_lower    REAL NOT NULL,
    p80_upper    REAL NOT NULL,
    model        TEXT NOT NULL,
    created_at   TEXT NOT NULL,
    PRIMARY KEY (vessel_class, origin_date, target_date)
);

CREATE INDEX IF NOT EXISTS idx_forecast_snapshots_lookup
    ON forecast_snapshots (vessel_class, target_date, horizon_days);
```

</details>

### Cold-Boot Seeding and Refresh Scripts

1. **Automatic Cold-Boot Seed (`ingest.bootstrap`)**: On FastAPI startup, if `observations` is empty, `backend/data/snapshot.json` (~200 KB columnar JSON) seeds `cache.db` offline.
2. **Refresh Snapshot from Live Feeds (`backend/scripts/refresh_snapshot.py`)**:

```bash
cd backend
python scripts/refresh_snapshot.py              # Pull all live adapters -> cache.db -> snapshot.json
python scripts/refresh_snapshot.py --days 730   # Export 2 years of history
python scripts/refresh_snapshot.py --skip-fetch # Export existing cache.db without network fetch
python scripts/refresh_snapshot.py --allow-stale # Allow export even if a source is rate-limited
```

3. **Generate Synthetic-Calibrated Baseline (`backend/scripts/generate_baseline_snapshot.py`)**:

```bash
cd backend
python scripts/generate_baseline_snapshot.py --days 1095
```

This stdlib-only generator stamps `provenance: "synthetic-calibrated"` so the UI explicitly labels synthetic baselines.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Training Forecasting Models

Model estimation (`SARIMAX(1, 1, 1)` on `log(rate)` with 4-fold rolling-origin backtesting) runs strictly offline via `backend/train.py` and never on the HTTP request path:

```bash
cd backend
python train.py                    # Fit all 4 classes + run 4-fold rolling backtest
python train.py --classes capesize # Fit a single vessel class
python train.py --refresh          # Pull live market data before fitting
python train.py --no-backtest      # Skip backtest scoring for faster iteration
```

`train.py` writes git-ignored pickles (`backend/models/sarimax_<class>.pkl`) and updates the committed `backend/models/metrics.json` read by `/api/forecast`.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Testing, Linting and Diagram Generation

| Suite                               | Command                                                                                                                                     | What It Verifies                                                                                                       |
| :---------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------ | :--------------------------------------------------------------------------------------------------------------------- |
| **Backend Lint, Format & Types**    | `cd backend && uv run ruff check . && uv run ruff format --check . && uvx pyrefly check .`                                                  | Style, formatting consistency, and static type safety across `app/`, `data/`, `models/`, and `tests/`                  |
| **Backend Pytest**                  | `cd backend && uv run pytest -v`                                                                                                            | API envelopes, redaction guards, berth resolution, costing, ingestion, SARIMAX model guarantees, and Phase 4 endpoints |
| **Frontend Lint, Format & Types**   | `npm run lint && npm run format:check && npm run typecheck`                                                                                 | `oxlint`, `oxfmt`, and strict TypeScript (`tsc -b`)                                                                    |
| **Frontend Unit & Component Tests** | `npm test`                                                                                                                                  | Vitest suite (`exportReport`, `cvcEngine`, `StatePanel`, `Forecast` page)                                              |
| **Production Build & E2E Smoke**    | `npm run build && npm run test:e2e`                                                                                                         | Vite bundle plus live 9-check API & UI smoke probe with automatic shutdown                                             |
| **Security & Secret Scan**          | `npm audit --audit-level=moderate && uvx pip-audit --path backend/.venv/Lib/site-packages --skip-editable && python scripts/secret-scan.py` | Known dependency CVEs and committed secrets / `.env` guardrails                                                        |
| **SVG Diagram Render**              | `npm run docs:diagrams`                                                                                                                     | Regenerates light and dark SVG architecture diagrams in `docs/diagrams/`                                               |

<p align="right"><a href="#readme-top">↑ Back to top</a></p>
