<a id="readme-top"></a>

# FreightIQ Developer Guide

Local engineering setup, SQLite WAL cache management, snapshot seeding, SARIMAX model training (`train.py`), diagram generation, and verification suites for **FreightIQ** (`SIH_Freight-Forecasting`).

<details open>
<summary><b>📑 Table of Contents</b></summary>

- [Local Environment Setup](#local-environment-setup)
  - [Toolchain and Runtime Versions](#toolchain-and-runtime-versions)
  - [Environment Configuration](#environment-configuration)
  - [Python Backend Setup](#python-backend-setup)
  - [React Frontend Setup](#react-frontend-setup)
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
> Use **CPython 3.11, 3.12, or 3.13** (3.12 recommended) for `backend/.venv`. On Python 3.14+, `statsmodels` and `pandas` binary wheels may not be available and `pip` will attempt a slow C/Fortran build from source. `./run.sh` automatically selects `python3.12` (or provisions it via `uv`).

- **Node.js**: `v18.0+` or `v20+` with `npm`.
- **Frontend Tooling**: TypeScript `~6.0.2` (`tsc -b`), Vite `^8.2.2`, and `oxlint ^1.79.0`.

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
python3.12 -m venv .venv

# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux / macOS:      source .venv/bin/activate
source .venv/bin/activate

pip install -r requirements-dev.txt
```

### React Frontend Setup

```bash
npm install
npm run dev
```

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Database Schema and Snapshot Seeding

### SQLite WAL Cache

`backend/data/cache.py` stores all market observations and adapter telemetry in `backend/data/cache.db` with Write-Ahead Logging (`PRAGMA journal_mode=WAL`). On connection initialization, `_migrate(conn)` inspects `PRAGMA table_info(source_status)` and idempotently adds `is_proxy`, `source_label`, and `notes`.

<details>
<summary><b>View SQLite Table Definitions (`observations` &amp; `source_status`)</b></summary>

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

| Suite | Command | What It Verifies |
| :--- | :--- | :--- |
| **Backend Pytest** | `cd backend && pytest tests -v` | Berth resolution (`berths.csv`), costing, adapter fault tolerance, circularity invariants |
| **Root Property Tests** | `pytest tests -v` | Hypothesis invariants (`p10 <= p50 <= p90`, break-even & discount monotonicity) |
| **Frontend Lint & Build** | `npm run lint && npm run build` | `oxlint` rules (`.oxlintrc.json`), TypeScript 6 (`tsc -b`), and Vite 8 production bundle |
| **Unified Orchestrator** | `./run.sh --test` | Runs backend `pytest`, root `pytest`, `npm run lint`, and `npm run build` together |
| **SVG Diagram Render** | `npm run docs:diagrams` | Regenerates light and dark SVG architecture diagrams in `docs/diagrams/` |

<p align="right"><a href="#readme-top">↑ Back to top</a></p>
