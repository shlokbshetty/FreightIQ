<a id="readme-top"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/header-dark.svg">
    <img alt="FreightIQ — Offline-resilient maritime freight forecasting and bulk vessel-chartering optimization" src="docs/assets/header-light.svg" width="100%">
  </picture>
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/License-MIT-9d5d2b?style=for-the-badge"></a>
  <a href="https://react.dev/"><img alt="React 19 and TypeScript 7" src="https://img.shields.io/badge/Frontend-React_19_%7C_TS_7-2563eb?style=for-the-badge&logo=react&logoColor=white"></a>
  <a href="https://fastapi.tiangolo.com/"><img alt="FastAPI and Python 3.11-3.14" src="https://img.shields.io/badge/Backend-FastAPI_%7C_Python_3.12-127a46?style=for-the-badge&logo=fastapi&logoColor=white"></a>
  <a href="https://www.statsmodels.org/"><img alt="Statsmodels SARIMAX" src="https://img.shields.io/badge/Econometrics-SARIMAX(1%2C1%2C1)-6d28d9?style=for-the-badge"></a>
  <a href="CHANGELOG.md"><img alt="Release v0.2.0" src="https://img.shields.io/badge/Version-v0.2.0-c87941?style=for-the-badge"></a>
</p>

<p align="center">
  <a href="docs/README.md">Docs</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="docs/ARCHITECTURE.md">Architecture</a> ·
  <a href="docs/API.md">API Reference</a> ·
  <a href="CONTRIBUTING.md">Contributing</a>
</p>

<br>

# What is FreightIQ?

**FreightIQ** (`SIH_Freight-Forecasting`) is an offline-resilient maritime freight forecasting and bulk vessel-chartering platform built for dry-bulk imports along India's East Coast (**Paradip, Visakhapatnam, Gangavaram, Dhamra, Gopalpur, Haldia, and Sagar/Sandheads**).

It pairs a **React 19 + TypeScript 7** command deck with a **FastAPI + Statsmodels SARIMAX** quantitative backend to forecast per-tonne freight rates across `Handysize`, `Supramax`, `Panamax`, and `Capesize` classes over 30-, 90-, and 180-day horizons. Every fixture evaluation resolves berth-level physical compatibility with tidal windows and anchorage lighterage, then compares **Spot**, **Consecutive Voyage Charter (CVC)**, and **Period Time Charter (PTC)** structures in USD and Indian Rupee Crores (`₹ Cr`).

<details open>
<summary><b>📑 Table of Contents</b></summary>

- [Key Features](#key-features)
- [Quick Start](#quick-start)
- [Architecture Overview](#architecture-overview)
- [Usage Examples](#usage-examples)
- [Configuration](#configuration)
- [Roadmap and Contributing](#roadmap-and-contributing)
- [License and Acknowledgements](#license-and-acknowledgements)

</details>

<br>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/divider-dark.svg">
    <img alt="Section divider" src="docs/assets/divider-light.svg" width="100%">
  </picture>
</p>

## Key Features

| Capability                                   | Description                                                                                                                                                                                                     |
| :------------------------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **📈 Log-Space SARIMAX & What-If Scenarios** | Fits `SARIMAX(1, 1, 1)` on `log(rate)` with z-scored exogenous drivers, annual Fourier terms, and monsoon indicators to emit asymmetric `p80`/`p95` bands, driver baselines, and interactive what-if repricing. |
| **🎯 Forecast vs. Actual Tracking**          | Evaluates rolling-origin checkpoints and matured live snapshots in SQLite (`forecast_snapshots`) with MAE, RMSE, Model MAPE, Persistence Baseline MAPE, and `p80` coverage.                                     |
| **⚓ Berth-Level Hydrographic Resolver**     | Evaluates 27 East Coast berths and 2 lighterage anchorages by commodity, LOA, beam, under-keel clearance (`0.4 m`), and tidal windows (`ACCEPT_ALL_TIDE`, `ACCEPT_HIGH_TIDE_ONLY`, `REJECT`).                   |
| **⚖️ 3-Way Chartering Arbiter**              | Compares multi-voyage **Spot**, **CVC** (volume discount, 70% BAF hedge, 45% queue reduction), and **Period TC** costs in `₹ Cr` alongside analytical break-even spot rates.                                    |
| **🚢 Multi-Port Split & Lighterage**         | Prices offshore transshipment via Sandheads or Sagar (`TONNES_PER_CM`) and evaluates two-port cargo splits (e.g., Gangavaram + Haldia) to avoid riverine draft limits.                                          |
| **📥 Validated CSV Upload & Alerts**         | Accepts dry-run/persisted CSV market or bunker uploads (`POST /api/data/upload`), flags statistical z-score/percentage spikes (`GET /api/alerts`), and exports CSV/JSON/Print decision briefs.                  |
| **🔌 Zero-Network Offline Resilience**       | Request handlers read strictly from a local SQLite WAL cache (`cache.db`) seeded from a committed `snapshot.json`, while the UI degrades to deterministic client fallbacks after an 8s timeout.                 |
| **🗺️ 10-View Maritime Command Deck**         | Interactive React-Leaflet East Coast route map, Recharts confidence-band projections, what-if macro sliders, market timing, idle planner, and Ctrl/Cmd+K quick navigation.                                      |

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/divider-dark.svg">
    <img alt="Section divider" src="docs/assets/divider-light.svg" width="100%">
  </picture>
</p>

## Quick Start

> [!IMPORTANT]
> Use **CPython 3.11–3.14** (managed via `uv` or `venv`) and **Node.js 22+**. Pre-trained SARIMAX models work offline out of the box via the committed `snapshot.json`.

### Option A: Cross-Platform Unified Launch (Windows / macOS / Linux)

```bash
git clone https://github.com/shlokbshetty/SIH_Freight-Forecasting.git
cd SIH_Freight-Forecasting
cp .env.example .env
npm install
cd backend && uv sync --frozen --group dev && uv run python train.py --no-backtest && cd ..
npm run dev
```

`npm run dev` (powered by `scripts/dev.mjs`) clears stale listeners, launches FastAPI on `:8000` and Vite on `:5173`, and tears down child process trees cleanly via `npm run stop` or `Ctrl-C`. Alternatively, run `./run.sh` (macOS / Linux / Git Bash) or `docker compose up --build` for the containerized Nginx + FastAPI stack.

<details>
<summary><b>Option B: Manual Setup (Windows PowerShell / Linux / macOS) &amp; Orchestrator Flags</b></summary>

#### 1. Backend Setup & Model Training

```bash
cd backend
python -m venv .venv

# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux / macOS:      source .venv/bin/activate
source .venv/bin/activate

pip install -r requirements-dev.txt
python train.py
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### 2. Frontend Setup (Second Terminal at Repo Root)

```bash
cp .env.example .env
npm install
npm run dev
```

#### 3. `./run.sh` Flags & Test Verification

```bash
./run.sh --setup      # Install dependencies and train models, then exit
./run.sh --offline    # Block all outbound network calls (FREIGHTIQ_OFFLINE=1)
./run.sh --retrain    # Refit all SARIMAX pickles before starting
./run.sh --test       # Run backend pytest, root Hypothesis suite, oxlint, and vite build
./run.sh --stop       # Terminate listeners on ports 8000 and 5173
```

</details>

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/divider-dark.svg">
    <img alt="Section divider" src="docs/assets/divider-light.svg" width="100%">
  </picture>
</p>

## Architecture Overview

<br>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/system-overview-dark.svg">
    <img alt="FreightIQ four-tier architecture diagram showing React UI, FastAPI gateway, SARIMAX and berth engines, and offline-first SQLite cache" src="docs/diagrams/system-overview-light.svg" width="100%">
  </picture>
</p>

FreightIQ separates slow background ingestion from latency-sensitive decision endpoints: scheduled adapters populate a local SQLite WAL cache (`cache.db`), while FastAPI handlers read only from pre-loaded SARIMAX pickles, cached series, and committed berth CSVs. If the API server is unavailable, the React client falls back after 8 seconds to deterministic local calculations in `src/lib/fallbacks.ts`.

For mathematical formulations, circularity guards, and end-to-end data flows, read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) or browse the [Documentation Hub](docs/README.md).

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/divider-dark.svg">
    <img alt="Section divider" src="docs/assets/divider-light.svg" width="100%">
  </picture>
</p>

## Usage Examples

Once the backend is running at `http://localhost:8000` (interactive Swagger UI at `/docs`), query forecasts, berth compatibility, and charter comparisons directly:

```bash
# 1. Forecast 90-day Panamax rates with a bunker stress scenario ($720/t VLSFO)
curl -s -X POST http://localhost:8000/api/forecast \
  -H "Content-Type: application/json" \
  -d '{"vessel_class":"Panamax","horizon_days":90,"history_days":180,"scenario":{"bunker":720.0}}'
```

```bash
# 2. Check Haldia berth compatibility & Sandheads lighterage for a 52,000 t thermal coal parcel
curl -s -X POST http://localhost:8000/api/match \
  -H "Content-Type: application/json" \
  -d '{"discharge_port_id":"haldia","cargo_tonnes":52000,"commodity":"thermal_coal"}'
```

```bash
# 3. Compare Spot vs CVC vs Period Time Charter across 4 Supramax voyages (Newcastle -> Paradip)
curl -s -X POST http://localhost:8000/api/contract \
  -H "Content-Type: application/json" \
  -d '{"load_port_id":"newcastle","discharge_port_id":"paradip","commodity":"thermal_coal","vessel_class":"Supramax","cargo_tonnes":55000,"num_voyages":4}'

# 4. Inspect rolling Forecast vs. Actual accuracy metrics & active statistical anomaly alerts
curl -s "http://localhost:8000/api/forecast/accuracy?vessel_class=Supramax&horizon_days=30"
curl -s "http://localhost:8000/api/alerts?z_threshold=2.0&pct_threshold=8.0"
```

> [!TIP]
> To prove 100% air-gapped operation, launch with `./run.sh --offline` (or `FREIGHTIQ_OFFLINE=1 uvicorn app.main:app --port 8000`) and inspect `GET /api/data/status`.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/divider-dark.svg">
    <img alt="Section divider" src="docs/assets/divider-light.svg" width="100%">
  </picture>
</p>

## Configuration

FreightIQ runs out of the box with zero API keys. Core environment variables in `backend/app/config.py` and `.env.example` control ports, offline boundaries, and refresh intervals:

| Variable                    | Default                                       | Scope    | Purpose                                                      |
| :-------------------------- | :-------------------------------------------- | :------- | :----------------------------------------------------------- |
| `VITE_API_BASE`             | `http://localhost:8000`                       | Frontend | Base URL for browser API requests                            |
| `FREIGHTIQ_OFFLINE`         | `False` (`0`)                                 | Backend  | Blocks all outbound HTTP calls; serves from `cache.db`       |
| `FREIGHTIQ_SCHEDULER`       | `True` (`1`)                                  | Backend  | Enables periodic background `APScheduler` market refreshes   |
| `FREIGHTIQ_REFRESH_MINUTES` | `60`                                          | Backend  | Interval in minutes between scheduled ingestion runs         |
| `FREIGHTIQ_STALE_MINUTES`   | `180`                                         | Backend  | Age threshold before `/api/data/status` marks a source stale |
| `FREIGHTIQ_CORS_ORIGINS`    | `http://localhost:5173,http://localhost:5174` | Backend  | Allowed CORS origins for the React client                    |

<details>
<summary><b>Additional Path, Timeout &amp; Optional Credential Overrides</b></summary>

| Variable                       | Default                                    | Scope        | Purpose                                                  |
| :----------------------------- | :----------------------------------------- | :----------- | :------------------------------------------------------- |
| `FREIGHTIQ_API_PORT`           | `8000`                                     | Orchestrator | FastAPI port used by `./run.sh`                          |
| `FREIGHTIQ_WEB_PORT`           | `5173`                                     | Orchestrator | Vite dev server port used by `./run.sh`                  |
| `FREIGHTIQ_REFRESH_ON_STARTUP` | `False` (`0`)                              | Backend      | Triggers a live network fetch during startup when `1`    |
| `FREIGHTIQ_HTTP_TIMEOUT`       | `15`                                       | Backend      | Outbound adapter HTTP timeout in seconds                 |
| `FREIGHTIQ_CACHE_DB`           | `backend/data/cache.db`                    | Backend      | SQLite WAL observation store path                        |
| `FREIGHTIQ_SNAPSHOT`           | `backend/data/snapshot.json`               | Backend      | Cold-boot columnar baseline snapshot path                |
| `FREIGHTIQ_METRICS`            | `backend/models/metrics.json`              | Backend      | Rolling-origin backtest metrics JSON path                |
| `FREIGHTIQ_AIS_FILE`           | `backend/data/reference/ais_positions.csv` | Backend      | Optional MarineCadastre AIS CSV path                     |
| `FRED_API_KEY`                 | Unset (Optional)                           | Backend      | Optional FRED key (falls back to public `fredgraph.csv`) |
| `TRADINGECONOMICS_KEY`         | Unset (Optional)                           | Backend      | Optional TradingEconomics credential for `BDIY:IND`      |

</details>

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/divider-dark.svg">
    <img alt="Section divider" src="docs/assets/divider-light.svg" width="100%">
  </picture>
</p>

## Roadmap and Contributing

- **Product Direction & Milestones**: See [ROADMAP.md](ROADMAP.md) and [VISION.md](VISION.md) for upcoming multi-port UI overlays, hybrid quantile stacking, and MILP laycan scheduling.
- **How to Contribute**: Read [CONTRIBUTING.md](CONTRIBUTING.md) for branching conventions, Conventional Commits, architectural invariants, and pre-commit checks (`./run.sh --test`).
- **Developer & Support Guides**: Check [DEVELOPMENT.md](DEVELOPMENT.md), [SUPPORT.md](SUPPORT.md), and [SECURITY.md](SECURITY.md).

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## License and Acknowledgements

Distributed under the **MIT License**. See [LICENSE](LICENSE) for full terms.

Port and berth physical dimensions are compiled from public Indian port-authority publications and documented with source URLs and caveats in [backend/data/ports/PROVENANCE.md](backend/data/ports/PROVENANCE.md).

<p align="right"><a href="#readme-top">↑ Back to top</a></p>
