<a id="readme-top"></a>

# FreightIQ Backend Service

FastAPI service powering FreightIQ. It ingests market and marine weather feeds on a background schedule, projects dry-bulk freight rates with log-space SARIMAX, resolves berth-level physical feasibility, and prices Spot vs. CVC vs. Period Time Charter structures.

<details open>
<summary><b>📑 Table of Contents</b></summary>

- [Quick Start](#quick-start)
- [Offline Guarantee](#offline-guarantee)
- [Refreshing the Snapshot](#refreshing-the-snapshot)
- [Training](#training)
- [Endpoints](#endpoints)
- [Berth-Level Physical Resolution](#berth-level-physical-resolution)
- [Data Sources and Proxy Disclosure](#data-sources-and-proxy-disclosure)
- [Failure Behavior and Request-Path Rule](#failure-behavior-and-request-path-rule)
- [Notes and Known Gaps](#notes-and-known-gaps)

</details>

<br>

## Quick Start

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python train.py
uvicorn app.main:app --reload --port 8000
```

Open `http://localhost:8000/docs` for Swagger UI. No API key, account, or outbound network access is required beyond `pip install`.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Offline Guarantee

`data/snapshot.json` is committed to the repository. On startup, `ingest.bootstrap()` seeds `data/cache.db` from it whenever `observations` is empty, so both API requests and `train.py` run offline.

```bash
FREIGHTIQ_OFFLINE=1 uvicorn app.main:app --port 8000
curl -s http://localhost:8000/api/data/status | python -m json.tool
```

Every seeded source reports `"is_stale": true` and every endpoint still answers—stale data is surfaced explicitly, never disguised.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Refreshing the Snapshot

Refresh `data/snapshot.json` whenever you want the committed offline baseline to reflect current market levels:

```bash
cd backend
source .venv/bin/activate

python scripts/refresh_snapshot.py              # Pull live adapters, then export snapshot.json
python scripts/refresh_snapshot.py --days 730   # Export 2 years instead of 3
python scripts/refresh_snapshot.py --skip-fetch # Export what is already cached
```

`refresh_snapshot.py` refuses to write if any source comes back stale unless `--allow-stale` is passed (which stamps `provenance: "live-partial"`). After refreshing, retrain and commit the updated baseline:

```bash
python train.py
git add data/snapshot.json models/metrics.json
```

<details>
<summary><b>Generating a Synthetic-Calibrated Baseline Without Market Access</b></summary>

If developing in an air-gapped environment, regenerate `data/snapshot.json` using only the Python standard library:

```bash
python scripts/generate_baseline_snapshot.py --days 1095
```

Levels, volatilities, and cross-correlations are set to realistic market ranges so the model has signal to fit, and `provenance` is stamped `"synthetic-calibrated"` so the UI labels it clearly.

</details>

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Training

```bash
python train.py                    # Fit all four classes with 4-fold rolling backtest
python train.py --classes capesize # Fit one vessel class
python train.py --refresh          # Pull live data first
python train.py --no-backtest      # Skip backtest scoring for fast iteration
```

Writes git-ignored `models/sarimax_<class>.pkl` pickles and updates `models/metrics.json`. Training never runs in a request handler; the API calls `SARIMAXResults.apply(..., refit=False)` to filter over the newest cached data in milliseconds.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Endpoints

| Method & Path | Purpose |
| :--- | :--- |
| `GET /api/ports` | Ports with constituent berths, lighterage nodes, provenance, and live congestion |
| `GET /api/ports/{port}/berths` | Berths for one port with source URL and date per row |
| `POST /api/match` | Evaluates every vessel class through the berth resolver for a parcel |
| `POST /api/forecast` | Historical series, SARIMAX forecast, `p80`/`p95` intervals, drivers, and accuracy |
| `POST /api/contract` | Multi-voyage Spot vs. CVC vs. Period TC comparison with break-even rate |
| `POST /api/contract/multiport` | Optimal two-port split discharge evaluation (e.g., Gangavaram + Haldia) |
| `GET /api/data/status` | Per-source `last_fetched`, `is_stale`, `age_minutes`, `is_proxy`, and `source_label` |
| `POST /api/data/refresh` | Triggers an immediate `ingest.refresh_all()` cycle |
| `GET /api/health` | Service liveness and `offline_mode` flag |

See [docs/API.md](../docs/API.md) for full schemas and JSON payload examples.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Berth-Level Physical Resolution

`data/ports/berths.csv` carries 27 berth rows (length, beam, draft, handled commodities, discharge rate, and source provenance) rather than flat port-level draft averages. `resolve_berth(port, commodity, vessel_draft, tonnage)` evaluates physical finality in strict order (**commodity** -> **LOA/beam** -> **draft**) and separates three commercial outcomes:

| Outcome | Meaning |
| :--- | :--- |
| `ACCEPT_ALL_TIDE` | Berths on arrival with `0.4 m` under-keel clearance (`UKC_MARGIN_M`); no tidal waiting |
| `ACCEPT_HIGH_TIDE_ONLY` | Fits only inside a high-water window (`draft_max_on_tide_m`), adding `0.5` waiting days |
| `REJECT` | Cannot berth as loaded; returns binding constraint and costed lighterage plan if available |

- **Visakhapatnam** models outer (~18 m, iron ore / coking coal) and inner (~14.5 m, thermal coal / fertilizer / general) basins in one table via each berth's commodity list.
- **Haldia** triggers costed barge lighterage via Sandheads or Sagar (`data/ports/lighterage_nodes.csv`), returning tonnes to lighten, barge trips, added days, and USD cost.

> [!WARNING]
> Berth dimensions are indicative figures compiled from public port-authority notices. Verify against operator publications before commercial use; see [`data/ports/PROVENANCE.md`](data/ports/PROVENANCE.md).

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Data Sources and Proxy Disclosure

Adapters using public stand-ins for licensed commercial feeds set `is_proxy = True`, which surfaces in `/api/data/status` and the UI's `DataOriginNotice`:

| Adapter | Source | Proxy? | Notes |
| :--- | :--- | :--- | :--- |
| `baltic` | TradingEconomics `BDIY:IND` | Yes | CFD quote tracking BDI; not a licensed Baltic Exchange assessment |
| `equity` | Yahoo `GOGL`, `SBLK` | Yes | Capesize-heavy (GOGL) and Supramax/Ultramax (SBLK) proxies |
| `commodity` | Yahoo `MTF=F`, `TIO=F`, FRED `PCOALAUUSDM` | No | Coal API2 and iron ore 62% Fe, falling back to FRED |
| `macro` | FRED `DEXINUS`, `DEXUSAL` | No | USD/INR and AUD/USD FX rates |
| `bunker` | `data/reference/bunker_vlsfo.csv` | Yes | Indicative monthly Singapore/Rotterdam VLSFO levels |
| `congestion` | `data/reference/congestion.json` | Yes | Curated anchorage counts and wait days |
| `ais` | Local MarineCadastre CSV dump | No | Optional static file (`FREIGHTIQ_AIS_FILE`); git-ignored |

- **ZIM Exclusion**: Container liner equity `ZIM` is excluded from dry-bulk regressors (`models/project.py`) to avoid cross-sector noise.
- **No Scraping**: MarineTraffic and VesselFinder are never scraped; `CongestionAdapter` uses a clean adapter interface ready for a licensed feed.
- **Time Interpolation**: Monthly series (FRED coal, VLSFO CSV) are time-interpolated (`_densify`) rather than forward-filled to eliminate 31-day staircase artifacts.
- **Circularity Guard**: `project.OWN_DRIVER` drops each vessel class's generating series from its own regressors so models learn cross-market relationships.

<details>
<summary><b>Optional Static AIS Dump Setup (`AISAdapter`)</b></summary>

Drop a MarineCadastre-format CSV (`MMSI, BaseDateTime, LAT, LON, SOG, VesselType, Length, Width, Draft`) at `data/reference/ais_positions.csv` or set `FREIGHTIQ_AIS_FILE`. Without it, `AISAdapter` reports itself unavailable at startup while all other endpoints operate normally.

</details>

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Failure Behavior and Request-Path Rule

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../docs/diagrams/forecast-contract-flow-dark.svg">
    <img alt="Request-path isolation diagram showing background ingestion to SQLite cache and zero-network SARIMAX and costing evaluation" src="../docs/diagrams/forecast-contract-flow-light.svg" width="100%">
  </picture>
</p>

Every `SourceAdapter.safe_fetch()` catches transport failures and falls back to cached SQLite rows marked `is_stale = True`. Missing model pickles degrade `/api/forecast` to `"model": "naive-fallback"`, missing `metrics.json` yields null accuracy fields, and new adapters go in `data/adapters/`—never inside a router.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Notes and Known Gaps

- **Python Version**: Pinned to CPython `3.11`–`3.13` (`3.12` preferred) so `statsmodels` and `pandas` install from pre-built wheels.
- **Frontend API & Offline Fallbacks**: The React UI calls `/api/ports`, `/api/match`, `/api/forecast`, `/api/contract`, `/api/contract/multiport`, `/api/evaluate`, and `/api/series` via `useApiResource` and `evaluateApi`, keeping `src/data/` and `src/lib/fallbacks.ts` as offline fallbacks. Keep `app/reference.py` aligned with `src/data/` while static fallback files remain active.
- **Indicative Berth Figures**: Port drafts change with dredging and siltation; treat `berths.csv` as perishable.
- **Baltic Guest Limit**: Without `TRADINGECONOMICS_KEY`, `baltic` degrades to cached `BDIY:IND` observations and reports stale.
- **`OWN_DRIVER` / `CLASS_DRIVERS` Coupling**: Both dictionaries (`models/project.py` and `data/ingest.py`) must remain synchronized; adding an automated invariant assertion is tracked in [ROADMAP.md](../ROADMAP.md).

<p align="right"><a href="#readme-top">↑ Back to top</a></p>
