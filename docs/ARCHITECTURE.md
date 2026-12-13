<a id="readme-top"></a>

# FreightIQ System Architecture

**FreightIQ** (`SIH_Freight-Forecasting`) couples econometric freight rate projection, berth-level hydrographic feasibility, and multi-voyage charter costing behind a strict **zero-network-on-request-path** guarantee.

<details open>
<summary><b>📑 Table of Contents</b></summary>

- [System Overview](#system-overview)
- [End-to-End Forecast and Charter Flow](#end-to-end-forecast-and-charter-flow)
- [Berth and Lighterage Resolution Cascade](#berth-and-lighterage-resolution-cascade)
- [Mathematical Formulations](#mathematical-formulations)
  - [Log-Space SARIMAX and Kalman Filtering](#log-space-sarimax-and-kalman-filtering)
  - [Circularity Guard](#circularity-guard)
  - [Vessel Immersion Draft and Lighterage](#vessel-immersion-draft-and-lighterage)
  - [Multi-Voyage Break-Even and Spot-Win Probability](#multi-voyage-break-even-and-spot-win-probability)
- [Core Functions and APIs](#core-functions-and-apis)
- [Technology Stack](#technology-stack)
- [Data Provenance and Offline Resilience](#data-provenance-and-offline-resilience)
- [Repository Layout](#repository-layout)

</details>

<br>

## System Overview

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="diagrams/system-overview-dark.svg">
    <img alt="Four-tier FreightIQ architecture connecting the React 19 UI, FastAPI routers, SARIMAX and berth engines, and SQLite WAL cache" src="diagrams/system-overview-light.svg" width="100%">
  </picture>
</p>

Requests flow from the React 19 Command Deck through 8 modular FastAPI routers to quantitative and hydrographic engines backed exclusively by local SQLite storage and pre-fitted pickles. When the backend is unavailable, `useApiResource` aborts after `8,000 ms` and switches to deterministic client-side fallbacks in `src/lib/fallbacks.ts`.

| Tier | Boundary | Key Modules |
| :--- | :--- | :--- |
| **Client (`src/`)** | React 19 SPA & 10 lazy-loaded views | `App.tsx`, `useApiResource.ts`, `api.ts`, `exportReport.ts`, `StatePanel.tsx`, `QuickNavModal.tsx` |
| **API (`backend/app/routers/`)** | Thin FastAPI HTTP controllers, validation & middleware | `main.py`, `schemas.py`, `errors.py`, `logging_config.py`, `routers/*.py` (incl. `alerts.py`) |
| **Services (`backend/app/services/`)** | Chartering, forecasting, alerts & market-data use cases | `forecasting.py`, `chartering.py`, `alerts.py`, `market_data.py`, `costing.py`, `rates.py` |
| **Engines (`backend/models/`, `ports/`)** | Log-SARIMAX forecasting, rolling accuracy & berth resolution | `models/project.py`, `data/ports/resolver.py`, `data/ports/schema.py` |
| **Data & Ingestion (`backend/data/`)** | Repository, WAL SQLite cache & failure-isolated adapters | `app/repository.py`, `data/cache.py`, `data/ingest.py`, `data/adapters/` |

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## End-to-End Forecast and Charter Flow

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="diagrams/forecast-contract-flow-dark.svg">
    <img alt="End-to-end data flow from background adapters and SQLite cache through Kalman-filtered SARIMAX and berth resolution to Spot, CVC, and PTC pricing" src="diagrams/forecast-contract-flow-light.svg" width="100%">
  </picture>
</p>

Background `APScheduler` jobs write market and weather observations to `cache.db`, keeping all HTTP handlers isolated from external network latency or failures. When a charter comparison arrives at `POST /api/contract`, the backend resolves the discharge berth turnaround, samples the SARIMAX trajectory at departure-spaced intervals, and prices Spot, CVC, and Period Time Charter side by side.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Berth and Lighterage Resolution Cascade

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="diagrams/berth-resolution-cascade-dark.svg">
    <img alt="Five-step physical berth compatibility cascade from commodity and hull geometry through all-tide, high-tide, and anchorage lighterage" src="diagrams/berth-resolution-cascade-light.svg" width="100%">
  </picture>
</p>

Ports such as Paradip and Visakhapatnam contain distinct quays and harbour basins that differ by several meters of permissible draft, so `resolver.resolve_berth()` evaluates every berth individually in `berths.csv`. Rejections report the binding constraint in order of physical finality (commodity, then LOA/beam, then draft), and draft-constrained riverine calls such as Haldia automatically generate a costed offshore lighterage plan via Sandheads or Sagar.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Mathematical Formulations

### Log-Space SARIMAX and Kalman Filtering

Freight rates are strictly positive and right-skewed, so `backend/models/project.py` fits `SARIMAX(1, 1, 1)` on the natural log of the daily per-tonne freight rate with standardized exogenous regressors and calendar harmonics:

```math
\begin{aligned}
y_t &= \log\left(\max\left(R_t,\; 10^{-6}\right)\right) \\
\Delta y_t &= c + \phi_1 \Delta y_{t-1} + \theta_1 \varepsilon_{t-1} + \varepsilon_t + \sum_{k \in \mathcal{F}_v} \beta_k \tilde{x}_{t,k} \\
\tilde{x}_{t,k} &= \frac{x_{t,k} - \mu_k}{\sigma_k}
\end{aligned}
```

where:
- $R_t$ is the daily per-tonne freight rate (`USD/tonne`) for vessel class $v$.
- $\mathcal{F}_v$ is the exogenous feature set `exog_features_for(v)` after applying the circularity guard.
- $\mu_k$ and $\sigma_k$ are the training-window mean and standard deviation stored in `ProjectionBundle` (`exog_mean`, `exog_std`).
- $\phi_1, \theta_1, c, \beta_k$ are estimated offline by `train.py` via L-BFGS (with an 800-step Nelder-Mead warm start fallback) and held fixed at request time using `SARIMAXResults.apply(..., refit=False)`.

Annual seasonality is represented without an intractable 365-day seasonal ARIMA order using a Fourier pair and a Bay of Bengal South-West Monsoon step indicator:

```math
\begin{aligned}
s_{\sin}(t) &= \sin\left(\frac{2\pi \cdot d(t)}{365.25}\right), \quad s_{\cos}(t) = \cos\left(\frac{2\pi \cdot d(t)}{365.25}\right) \\
m(t) &= \begin{cases} 1, & \text{month}(t) \in \{6, 7, 8, 9\} \\ 0, & \text{otherwise} \end{cases}
\end{aligned}
```

where:
- $d(t)$ is the day-of-year (`1..366`) at date $t$.
- $m(t)$ flags the June–September South-West Monsoon period.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

### Circularity Guard

Because vessel-class spot rates (`freight.rate.<class>`) are calibrated from class-specific market proxies in `backend/data/ingest.py`, `OWN_DRIVER` removes each class's generating series from its own regressor list so the model learns genuine cross-market signal rather than a trivial identity:

| Vessel Class | Excluded Own Driver | Retained Exogenous Market & Calendar Drivers |
| :--- | :--- | :--- |
| `capesize` | `log_gogl` | `log_bdi`, `log_sblk`, `log_bunker`, `log_coal`, `log_iron_ore`, `log_usdinr`, `monsoon`, `month_sin`, `month_cos` |
| `panamax` | `log_bdi` | `log_gogl`, `log_sblk`, `log_bunker`, `log_coal`, `log_iron_ore`, `log_usdinr`, `monsoon`, `month_sin`, `month_cos` |
| `supramax` | `log_sblk` | `log_bdi`, `log_gogl`, `log_bunker`, `log_coal`, `log_iron_ore`, `log_usdinr`, `monsoon`, `month_sin`, `month_cos` |
| `handysize` | `log_sblk` | `log_bdi`, `log_gogl`, `log_bunker`, `log_coal`, `log_iron_ore`, `log_usdinr`, `monsoon`, `month_sin`, `month_cos` |

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

### Vessel Immersion Draft and Lighterage

Part-cargo vessels float higher than full-deadweight vessels, which often separates an all-tide berth from a tide-bound or lightered call. `resolver.py` interpolates arrival draft and computes required offshore transshipment when draft plus under-keel clearance (`0.4 m`) exceeds the berth's high-water limit:

```math
\begin{aligned}
D_{\text{arr}} &= D_{\text{ballast}} + \left(D_{\text{laden}} - D_{\text{ballast}}\right) \cdot \min\left(1,\; \max\left(0,\; \frac{W}{W_{\text{max}}}\right)\right) \\
D_{\text{req}} &= D_{\text{arr}} + D_{\text{UKC}} \\
W_{\text{light}} &= \max\left(0,\; \left(D_{\text{req}} - D_{\text{tide}}\right) \cdot 100 \cdot \tau_v\right)
\end{aligned}
```

where:
- $D_{\text{ballast}}, D_{\text{laden}}$ are the vessel class's ballast and laden drafts (`m`), and $W / W_{\text{max}}$ is parcel tonnage divided by maximum DWT.
- $D_{\text{UKC}} = 0.4\text{ m}$ is the operator under-keel clearance margin (`UKC_MARGIN_M`).
- $D_{\text{tide}}$ is the berth's maximum high-water draft (`draft_max_on_tide_m`).
- $\tau_v \in \{38, 52, 66, 108\}\text{ t/cm}$ is the class immersion factor (`TONNES_PER_CM`) for `Handysize`, `Supramax`, `Panamax`, and `Capesize`.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

### Multi-Voyage Break-Even and Spot-Win Probability

Across a programme of $N$ voyages of parcel size $W$, `backend/app/costing.py` computes the average Spot freight rate at which Spot and CVC break even, along with the probability that Spot outperforms CVC given correlated forecast errors ($\rho = 0.7$):

```math
\begin{aligned}
r_{\text{BE}} &= \frac{C_{\text{CVC}} - C_{\text{non-freight,Spot}}}{N \cdot W} \\
\sigma_{\bar{r}} &= \bar{\sigma} \sqrt{\frac{1 + (N - 1)\rho}{N}} \\
P(\text{Spot wins}) &= \Phi\left(\frac{r_{\text{BE}} - \bar{r}}{\sigma_{\bar{r}}}\right) = \frac{1}{2}\left(1 + \mathrm{erf}\left(\frac{r_{\text{BE}} - \bar{r}}{\sigma_{\bar{r}}\sqrt{2}}\right)\right)
\end{aligned}
```

where:
- $C_{\text{CVC}}$ is total CVC cost (`USD`) including discounted base freight, 70% BAF hedge (`CVC_BAF_HEDGE = 0.7`), port charges, 45% queue reduction (`CVC_WAIT_REDUCTION = 0.45`), and lighterage.
- $C_{\text{non-freight,Spot}}$ is total Spot bunker deviation, port charges, expected demurrage, and lighterage (`USD`).
- $\bar{r}$ and $\bar{\sigma}$ are the mean forecast freight rate and per-voyage standard deviation across the $N$ departure dates, and $\rho = 0.7$ (`RATE_ERROR_CORRELATION`) accounts for serial error correlation across consecutive departures.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Core Functions and APIs

| Name | Signature | Returns | Example |
| :--- | :--- | :--- | :--- |
| `project.fit` | `fit(frame, vessel_class, order=(1, 1, 1))` | `ProjectionBundle` | `fit(frame, "panamax")` |
| `project.forecast` | `forecast(bundle, frame, horizons=(30,90,180), scenario=None)` | `dict` (history, forecast, p80/p95, drivers) | `forecast(bundle, frame, (90,), {"log_bunker": math.log(720)})` |
| `resolver.resolve_berth` | `resolve_berth(port, commodity, vessel_draft, tonnage, *, loa_m=None, beam_m=None, allow_lighterage=True)` | `BerthResolution` | `resolve_berth("Haldia", "thermal_coal", 12.15, 52000)` |
| `rates.build_rate_curve` | `build_rate_curve(state, vessel_class, steps=400)` | `RateCurve` | `build_rate_curve(state, "Supramax", 180)` |
| `costing.evaluate` | `evaluate(*, load_port_id, discharge_port_id, vessel_class, cargo_tonnes, num_voyages, ...)` | `dict` (Spot/CVC/PTC totals in `₹ Cr`, break-even) | `evaluate(load_port_id="newcastle", discharge_port_id="paradip", ...)` |

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Technology Stack

| Layer | Technology | Role in FreightIQ |
| :--- | :--- | :--- |
| **Frontend UI** | React `19.3`, TypeScript `7.0`, Vite `8.4`, React Router `7.18` | 10 analytical chartering screens with strict type safety and sub-second HMR |
| **Geospatial & Charts** | React-Leaflet `5.0` (`Leaflet 1.9.4`), Recharts `3.11` | East Coast port/anchorage maps and `p80`/`p95` confidence-band charts |
| **Backend API** | FastAPI `0.168`, Uvicorn `0.56`, Pydantic `2.14` | Async REST gateway with OpenAPI docs, `X-Request-ID` tracing, and uniform error envelopes |
| **Econometrics** | `statsmodels 0.15`, `pandas 3.1`, `numpy 2.5` | State-space SARIMAX Kalman filtering with exogenous drivers and calendar harmonics |
| **Ingestion & Storage** | `APScheduler 3.11`, `yfinance 1.8`, `fredapi 0.5`, `sqlite3` (WAL) | Failure-isolated market/weather feeds backed by SQLite WAL storage and `ObservationRepository` |
| **Tooling & Verification** | `uv`, `ruff`, `pyrefly`, `oxlint`, `oxfmt`, `pytest`, `Vitest`, Docker Compose, GitHub Actions | Locked deps, linting/formatting/typechecking, unit/model/E2E tests, secret scanning, CI/CD & containers |

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Design Decisions

1. **Zero-Network Request Path**: All HTTP handlers read exclusively from SQLite (`cache.db`) via `ObservationRepository` and pre-trained `sarimax_<class>.pkl` bundles. Network feeds run only in `APScheduler` or explicit `POST /api/data/refresh`, and `snapshot.json` seeds cold boots so the service starts and serves all routes offline.
2. **Four-Layer Backend Separation**: Routers (`app/routers/`) handle HTTP binding and response models only; business orchestration lives in `app/services/` (`forecasting.py`, `chartering.py`, `market_data.py`); data access is isolated behind `ObservationRepository` (`app/repository.py`); and econometric modelling lives in `models/project.py`.
3. **Shared Chartering Pipeline**: `services/chartering.py` (`price_voyage_programme`) consolidates rate sampling, bunker lookup, berth resolution, and costing arithmetic used by both `/api/contract` and `/api/evaluate`, preventing divergence between endpoints.
4. **Log-Space SARIMAX with Circularity Guard**: Estimating in log space guarantees strictly positive prediction intervals, while `OWN_DRIVER` drops each vessel class's generating proxy from its regressors so cross-market drivers carry real signal.
5. **Uniform Error Envelope & Log Redaction**: `app/errors.py` returns consistent JSON (`detail` + `error.{code,message,request_id}`) across domain, HTTP, validation, and 500 errors, while `JsonFormatter` and `RedactingLogFilter` scrub credentials, query secrets, and internal filesystem paths from all logs and adapter errors.
6. **Environment-Driven Configuration**: `app/config.py` validates tunable paths, timeouts, logging format/level, offline flags, CORS origins, and FX (`FREIGHTIQ_USD_INR`) via a frozen `Settings` dataclass.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Data Provenance and Offline Resilience

- **Proxy Transparency (`is_proxy`)**: Adapters using public stand-ins for licensed feeds (such as TradingEconomics `BDIY:IND` CFD quotes, `GOGL`/`SBLK` shipping equities, or `bunker_vlsfo.csv`) set `is_proxy = True`, which propagates through `/api/data/status` to `DataOriginNotice` in the UI.
- **Cold-Boot Snapshot (`snapshot.json`)**: On startup, if `cache.db` has no observations, `ingest.bootstrap()` seeds SQLite from `backend/data/snapshot.json` (~200 KB) so every endpoint and `train.py` work without network access.
- **Graceful Degradation**: Failed adapters return cached rows marked `is_stale = True`, missing model pickles degrade to a random walk (`naive-fallback`), and an unreachable backend triggers `src/lib/fallbacks.ts` in the browser.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Repository Layout

<details>
<summary><b>Expand Full Directory Tree</b></summary>

```text
SIH_Freight-Forecasting/
├── backend/
│   ├── app/
│   │   ├── main.py                       # FastAPI lifespan, middleware, error handlers & routers
│   │   ├── config.py                     # Validated environment Settings & path configuration
│   │   ├── logging_config.py             # Structured JSON/text logging & request_id context
│   │   ├── errors.py                     # Domain exceptions & uniform JSON error envelopes
│   │   ├── repository.py                 # ObservationRepository wrapping SQLite WAL cache
│   │   ├── costing.py                    # Spot vs CVC vs PTC costing & multi-port splits
│   │   ├── deps.py                       # AppState dependency injection & staleness checks
│   │   ├── rates.py                      # Departure-spaced RateCurve builder
│   │   ├── reference.py                  # Port & vessel class physical specifications
│   │   ├── schemas.py                    # Strict Pydantic v2 request/response contracts
│   │   ├── services/                     # alerts.py, chartering.py, forecasting.py, market_data.py
│   │   └── routers/                      # Thin controllers: alerts, contract, evaluate, forecast, match, ports, series, status
│   ├── data/
│   │   ├── cache.py                      # SQLite WAL store (observations, source_status, forecast_snapshots)
│   │   ├── ingest.py                     # Cold-boot bootstrap & adapter refresh orchestration
│   │   ├── snapshot.json                 # Committed columnar baseline snapshot
│   │   ├── adapters/                     # baltic, equity, commodity, macro, fred, bunker, congestion, weather, ais
│   │   ├── ports/                        # berths.csv (27), lighterage_nodes.csv (2), PROVENANCE.md, resolver.py, schema.py
│   │   └── reference/                    # bunker_vlsfo.csv, congestion.json, corridors.json
│   ├── models/
│   │   ├── project.py                    # Log-SARIMAX fitting, Kalman filtering & backtests
│   │   └── metrics.json                  # Committed rolling-origin backtest metrics
│   ├── scripts/                          # refresh_snapshot.py & generate_baseline_snapshot.py
│   ├── tests/                            # API, redaction, backend design, Phase 4, model, berth, economics & ingestion tests
│   ├── Dockerfile                        # Backend container image (uvicorn + uv lockfile)
│   └── train.py                          # Offline SARIMAX trainer producing sarimax_<class>.pkl
├── src/
│   ├── components/                       # Layout (Header, Sidebar, QuickNavModal, ConnectionBadge) & common (StatePanel, etc.)
│   ├── context/                          # DataStatusProvider & live/stale/offline context
│   ├── data/                             # Offline fallback port, vessel & mock datasets
│   ├── hooks/                            # useApiResource hook with 8s timeout fallback
│   ├── lib/                              # api.ts, apiTypes.ts, cvcEngine.ts, evaluateApi.ts, exportReport.ts, fallbacks.ts, geo.ts
│   ├── pages/                            # 10 lazy-loaded views (CommandCenter, Map, Forecast, Matcher, ContractComparison, etc.)
│   ├── store/                            # charterStore/Context & themeStore/Context
│   └── test/                             # Vitest setup and test utilities
├── .github/workflows/                    # ci.yml (PR checks), main-smoke.yml (push smoke), docs-check.yml
├── data/                                 # Historical BDI CSVs, WPI PDF/CSV & parquet/joblib models
├── docker/                               # nginx.conf reverse proxy configuration
├── docs/                                 # Canonical documentation, SVG assets & diagrams
├── scripts/                              # dev.mjs, e2e-smoke.mjs, secret-scan.py, render_diagrams.py
├── compose.yaml                          # Full-stack Docker Compose orchestration
├── Dockerfile.frontend                   # Multi-stage Vite build + Nginx frontend image
├── vitest.config.ts                      # Frontend Vitest configuration
└── run.sh                                # Unified Unix setup, training, testing & launch script
```

</details>

<p align="right"><a href="#readme-top">↑ Back to top</a></p>
