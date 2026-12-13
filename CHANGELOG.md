# Changelog

All notable changes to **FreightIQ** (`SIH_Freight-Forecasting`) are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- **Interactive What-If Scenarios & Live Accuracy Tracking**: Exposed SARIMAX `driver_baselines` on `POST /api/forecast`, added `forecast_snapshots` persistence in SQLite WAL cache, and implemented `GET /api/forecast/accuracy` with MAE, RMSE, MAPE, baseline MAPE, and 80% PI coverage metrics.
- **Statistical Alerts & Validated CSV Upload**: Added `GET /api/alerts` (z-score/5-day percentage spike detection, congestion, and weather anomalies) and `POST /api/data/upload` (`metric_series` and `bunker_vlsfo` CSV validation with dry-run mode and traversal checks).
- **Report Exports & UI Overhaul**: Added RFC 4180 CSV builders with spreadsheet formula neutralization, JSON downloaders, print briefs, accessible `StatePanel` loading/empty/error states, `Ctrl/Cmd+K` `QuickNavModal`, responsive `<768px` drawer navigation, and route-level code splitting.
- **Security, Tooling, Testing & CI**: Added adapter/log secret redaction (`base.py` & `RedactingLogFilter`), uniform error envelopes (`X-Request-ID`), `backend/pyproject.toml` + `uv.lock`, Docker Compose stack, `scripts/dev.mjs`, `scripts/e2e-smoke.mjs`, `scripts/secret-scan.py`, Vitest frontend tests, SARIMAX model verification tests, and GitHub Actions workflows (`ci.yml`, `main-smoke.yml`).

## [v0.2.0] - 2026-10-28

### Added

- **Log-Space SARIMAX Engine (`backend/models/project.py`, `backend/train.py`)**:
  - Fitted per-class `SARIMAX(1, 1, 1)` models on `log(rate)` with z-scored exogenous regressors, annual Fourier terms, and Bay of Bengal monsoon indicators.
  - Added Nelder-Mead simplex warm-start fallback (`_fit_with_warm_start`), zero-refit request-time Kalman filtering (`SARIMAXResults.apply(..., refit=False)`), driver decomposition, scenario overrides, and 4-fold rolling-origin backtesting.
- **Berth-Level Physical & Lighterage Resolver (`backend/data/ports/resolver.py`, `berths.csv`, `lighterage_nodes.csv`, `PROVENANCE.md`)**:
  - Added berth-by-berth resolution (`ACCEPT_ALL_TIDE`, `ACCEPT_HIGH_TIDE_ONLY`, `REJECT`) across Paradip, Visakhapatnam (outer vs. inner harbour), Gangavaram, Dhamra, Gopalpur, and Haldia.
  - Added automated lighterage planning (`LighteragePlan`) via Sandheads and Sagar anchorages using class immersion rates (`TONNES_PER_CM`).
- **Period Time Charter (`ptc`) & Multi-Port Split (`backend/app/costing.py`, `backend/app/routers/contract.py`)**:
  - Added 3-way structure comparison (`spot` vs. `cvc` vs. `ptc`) in `POST /api/contract`.
  - Added `POST /api/contract/multiport` to optimize splitting parcels across two discharge ports.
- **Evaluate Compatibility Router (`backend/app/routers/evaluate.py`)**:
  - Added `GET /api/ports/catalog` and `POST /api/evaluate` translating uppercase evaluator codes to canonical backend models.
- **SQLite WAL Cache & Offline Snapshot (`backend/data/cache.py`, `backend/data/snapshot.json`)**:
  - Added cold-boot seeding (`ingest.bootstrap`), proxy flags (`is_proxy`, `source_label`), and raw series/status endpoints.
- **React 19 Operational Command Deck (`src/`)**:
  - Added 10 analytical views with `DataStatusProvider`, `ConnectionBadge`, `DataOriginNotice`, and 8-second timeout fallback switching (`src/lib/api.ts`, `src/lib/fallbacks.ts`).
- **Unified Process-Group Orchestrator (`run.sh`)**: Added single-script setup, CPython 3.12 detection, `--offline`, `--retrain`, and `--test` flags.

### Changed

- Corrected per-tonne freight rate ordering in backend economics so economies of scale hold (`Capesize < Panamax < Supramax < Handysize` in USD/tonne).
- Resampled sparse monthly macro/bunker series using time-based linear interpolation (`_densify`) rather than staircase forward-filling.

### Removed

- Excluded container liner equity `ZIM` from dry-bulk SARIMAX regressors (`FEATURES`) to prevent cross-sector noise.

### Fixed

- Added `OWN_DRIVER` circularity guard in `backend/models/project.py` so each vessel class drops the proxy series that generated its target in `backend/data/ingest.py`.
