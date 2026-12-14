<a id="readme-top"></a>

# FreightIQ REST API and Schema Reference

Complete reference for the **FreightIQ FastAPI Service** (`backend/app/main.py`, version `0.2.0`), covering transport semantics, endpoint contracts (`backend/app/schemas.py`), JSON payloads, and error/fallback behavior.

<details open>
<summary><b>📑 Table of Contents</b></summary>

- [Base URL, CORS and Transport Semantics](#base-url-cors-and-transport-semantics)
- [Endpoint Summary](#endpoint-summary)
- [Health and Reference Endpoints](#health-and-reference-endpoints)
  - [GET /api/health](#get-apihealth)
  - [GET /api/ports](#get-apiports)
  - [GET /api/ports/{port_key}/berths](#get-apiportsport_keyberths)
- [Decision and Forecasting Endpoints](#decision-and-forecasting-endpoints)
  - [POST /api/match](#post-apimatch)
  - [POST /api/forecast](#post-apiforecast)
  - [GET /api/forecast/accuracy](#get-apiforecastaccuracy)
  - [POST /api/contract](#post-apicontract)
  - [POST /api/contract/multiport](#post-apicontractmultiport)
  - [GET /api/ports/catalog and POST /api/evaluate](#get-apiportscatalog-and-post-apievaluate)
- [Alerts, Time-Series and Data Health Endpoints](#alerts-time-series-and-data-health-endpoints)
  - [GET /api/alerts](#get-apialerts)
  - [GET /api/series and GET /api/series/metrics](#get-apiseries-and-get-apiseriesmetrics)
  - [GET /api/data/status, POST /api/data/refresh and POST /api/data/upload](#get-apidatastatus-post-apidatarefresh-and-post-apidataupload)

</details>

<br>

## Base URL, CORS and Transport Semantics

- **Default Base URL**: `http://localhost:8000` (configured via `VITE_API_BASE` on the frontend and `FREIGHTIQ_API_PORT` in `./run.sh`).
- **Interactive OpenAPI Docs**: Swagger UI at `/docs`, ReDoc at `/redoc`, and schema JSON at `/openapi.json`.
- **Authentication & Tracing**: None required. Every HTTP response carries an `X-Request-ID` header, and error responses follow a uniform envelope (`detail` plus `error.{code,message,request_id}`) defined in `backend/app/errors.py`. CORS is restricted by `FREIGHTIQ_CORS_ORIGINS` (defaults to `http://localhost:5173,http://localhost:5174` for `GET`, `POST`, and `OPTIONS`).
- **Client Timeout (`src/lib/api.ts`)**: Browser `fetch` calls enforce an `8000ms` `AbortController` timeout. On timeout or non-2xx responses, `useApiResource` switches to deterministic fallbacks (`src/lib/fallbacks.ts`).

> [!NOTE]
> All request handlers obey a strict **zero-network-on-request-path** invariant: they read exclusively from `backend/data/cache.db`, pre-loaded `ProjectionBundle` pickles, and committed port/reference CSVs.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Endpoint Summary

| Method & Path | Router | Tag | Purpose |
| :--- | :--- | :--- | :--- |
| `GET /api/health` | `main.py` | `meta` | Service liveness check and `offline_mode` flag |
| `GET /api/ports` | `ports.py` | `reference` | All ports, berths, lighterage nodes, vessel specs, and congestion |
| `GET /api/ports/{port_key}/berths` | `ports.py` | `reference` | Berth dimensions, drafts, commodities, and provenance for one port |
| `GET /api/ports/catalog` | `evaluate.py` | `evaluate` | Flat port catalog in uppercase evaluator codes (`PPA`, `VIZAG`, etc.) |
| `POST /api/match` | `match.py` | `match` | Evaluates all 4 vessel classes against berths and lighterage nodes |
| `POST /api/forecast` | `forecast.py` | `forecast` | Log-SARIMAX rate projection (`30`/`90`/`180`d), `p80`/`p95` bands, drivers & `driver_baselines` |
| `GET /api/forecast/accuracy` | `forecast.py` | `forecast` | Rolling-origin vs. actual checkpoint metrics, baseline comparison & matured snapshots |
| `POST /api/contract` | `contract.py` | `contract` | Multi-voyage Spot vs. CVC vs. Period Time Charter (`ptc`) comparison |
| `POST /api/contract/multiport` | `contract.py` | `contract` | Optimizes splitting a single parcel across two discharge ports |
| `POST /api/evaluate` | `evaluate.py` | `evaluate` | Compatibility Spot vs. CVC evaluator with `p10`/`p50`/`p90` voyage rates |
| `GET /api/alerts` | `alerts.py` | `alerts` | Statistical z-score/5-day % market & bunker spikes, congestion, and weather alerts |
| `GET /api/series` | `series.py` | `series` | Cached time-series observations by metric list or prefix |
| `GET /api/series/metrics` | `series.py` | `series` | Available metric names grouped by adapter namespace |
| `GET /api/data/status` | `status.py` | `data` | Per-adapter freshness, `is_stale`, `is_proxy`, and startup warnings |
| `POST /api/data/refresh` | `status.py` | `data` | Triggers an immediate synchronous run of `ingest.refresh_all()` |
| `POST /api/data/upload` | `status.py` | `data` | Validates (`dry_run`) and ingests CSV market series or bunker quote files |

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Health and Reference Endpoints

### `GET /api/health`

Returns service liveness and whether `FREIGHTIQ_OFFLINE` is enabled.

```json
{
  "status": "ok",
  "offline_mode": false,
  "env": "development"
}
```

### `GET /api/ports`

Returns all East Coast India discharge ports (`paradip`, `vizag`, `gangavaram`, `gopalpur`, `dhamra`, `sagar-sandheads`, `haldia`) with constituent berths from `berths.csv`, lighterage anchorages from `lighterage_nodes.csv`, live congestion, global loading ports, and vessel specs.

<details>
<summary><b>Sample 200 OK Response (Abbreviated)</b></summary>

```json
{
  "as_of": "2026-10-28T16:50:00+00:00",
  "sources_stale": [],
  "provenance": {
    "berth_rows": 27,
    "lighterage_rows": 2
  },
  "commodities": ["coking_coal", "fertilizer", "general", "iron_ore", "limestone", "thermal_coal"],
  "discharge_ports": [
    {
      "id": "paradip",
      "name": "Paradip",
      "state": "Odisha",
      "lat": 20.2648,
      "lng": 86.6754,
      "berth_port_name": "Paradip",
      "is_anchorage": false,
      "deepest_berth_m": 16.5,
      "deepest_on_tide_m": 17.1,
      "live": {
        "wait_days": 2.4,
        "vessels_at_anchor": 7,
        "observed_at": "2026-10-28",
        "source": "reference:congestion.json"
      },
      "berths": [
        {
          "berth_id": "PAR-IOB",
          "port": "Paradip",
          "berth_name": "Iron Ore Berth (Mechanised)",
          "loa_max_m": 260.0,
          "beam_max_m": 43.0,
          "draft_max_m": 16.5,
          "draft_max_on_tide_m": 17.1,
          "commodities": ["iron_ore", "coking_coal"],
          "discharge_rate_tpd": 35000,
          "source_url": "https://paradipport.gov.in/",
          "source_date": "2025-11"
        }
      ],
      "lighterage_nodes": []
    }
  ],
  "loading_ports": [
    {
      "id": "newcastle",
      "name": "Newcastle",
      "country": "Australia",
      "lat": -32.9283,
      "lng": 151.7817
    }
  ],
  "vessel_specs": {
    "Handysize": {"dwt": 32000, "loa_m": 180.0, "beam_m": 28.0, "laden_draft_m": 10.2},
    "Supramax": {"dwt": 58000, "loa_m": 199.0, "beam_m": 32.3, "laden_draft_m": 12.8},
    "Panamax": {"dwt": 76000, "loa_m": 225.0, "beam_m": 32.3, "laden_draft_m": 14.2},
    "Capesize": {"dwt": 180000, "loa_m": 292.0, "beam_m": 45.0, "laden_draft_m": 18.2}
  }
}
```

</details>

### `GET /api/ports/{port_key}/berths`

Returns all berths and lighterage nodes for a single port. Accepts either a slug (`vizag`, `paradip`, `haldia`) or canonical name (`Visakhapatnam`, `Paradip`, `Haldia`). Returns `404 Not Found` if no berth or anchorage data exists for `port_key`.

<details>
<summary><b>Sample Request &amp; 200 OK Response (Haldia)</b></summary>

```http
GET /api/ports/haldia/berths
```

```json
{
  "port": "Haldia",
  "berths": [
    {
      "berth_id": "HAL-4",
      "port": "Haldia",
      "berth_name": "Berth 4 (Coal / Bulk)",
      "loa_max_m": 230.0,
      "beam_max_m": 33.5,
      "draft_max_m": 8.2,
      "draft_max_on_tide_m": 9.1,
      "commodities": ["thermal_coal", "coking_coal", "limestone"],
      "discharge_rate_tpd": 12000,
      "source_url": "https://smportkolkata.shipping.gov.in/",
      "source_date": "2025-11"
    }
  ],
  "lighterage_nodes": [
    {
      "node_id": "SANDHEADS",
      "port": "Haldia",
      "node_name": "Sandheads Anchorage",
      "max_draft_m": 18.0,
      "barge_size_t": 2500,
      "transfer_rate_tpd": 8000,
      "cost_usd_per_t": 6.5
    }
  ],
  "provenance": {}
}
```

</details>

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Decision and Forecasting Endpoints

### `POST /api/match`

Evaluates all four vessel classes (`Handysize`, `Supramax`, `Panamax`, `Capesize`) through `resolve_berth()` for a cargo parcel and ranks `ACCEPT_ALL_TIDE` ahead of `ACCEPT_HIGH_TIDE_ONLY` ahead of `REJECT`.

| Field | Type & Default | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `discharge_port_id` | `str` (Required) | Valid slug or name | Target port, e.g., `"vizag"`, `"paradip"`, `"haldia"` |
| `cargo_tonnes` | `int` (Required) | `> 0`, `<= 400000` | Parcel size in metric tonnes |
| `load_port_id` | `str \| null` (`null`) | Optional | Load port slug |
| `commodity` | `str` (`"thermal_coal"`) | Normalised commodity | `"thermal_coal"`, `"coking_coal"`, `"iron_ore"`, `"limestone"`, `"fertilizer"` |
| `vessel_draft_m` | `float \| null` (`null`) | `> 0`, `<= 30` | Optional explicit draft override in meters |

```json
{
  "discharge_port_id": "haldia",
  "cargo_tonnes": 52000,
  "commodity": "thermal_coal"
}
```

<details>
<summary><b>Sample 200 OK Response (Haldia + Sandheads Lighterage Plan)</b></summary>

```json
{
  "discharge_port_id": "haldia",
  "discharge_port_name": "Haldia",
  "commodity": "thermal_coal",
  "cargo_tonnes": 52000,
  "as_of": "2026-10-28T16:50:00+00:00",
  "sources_stale": [],
  "provenance": {},
  "recommendations": [
    {
      "vessel_class": "Supramax",
      "outcome": "REJECT",
      "reason": "Draft 12.15m + 0.40m UKC exceeds Haldia Berth 4 tidal limit 9.10m; lighterage available via Sandheads",
      "laden_draft_m": 12.15,
      "berth": null,
      "turnaround_days": 8.42,
      "estimated_rate_usd_per_t": 15.84,
      "lighterage": {
        "node_id": "SANDHEADS",
        "node_name": "Sandheads Anchorage",
        "tonnes_to_lighten": 17940.0,
        "barge_trips": 8,
        "added_days": 2.99,
        "cost_usd": 116610.0,
        "resulting_draft_m": 8.7,
        "onward_berth_id": "HAL-4",
        "onward_outcome": "ACCEPT_HIGH_TIDE_ONLY",
        "narrative": "Lighten 17,940t at Sandheads (8 barge trips, +3.0d, $116.6k) to reach 8.70m for Haldia Berth 4 on high water.",
        "provenance": {
          "source_url": "https://smportkolkata.shipping.gov.in/",
          "source_date": "2025-11"
        }
      },
      "considered": []
    }
  ]
}
```

</details>

**Error Responses**: `404 Not Found` for unknown `discharge_port_id`; `422 Unprocessable Entity` when `cargo_tonnes` is outside `(0, 400000]`.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

### `POST /api/forecast`

Projects daily freight rates (`USD/tonne`) using the pre-trained log-SARIMAX bundle (`SARIMAXResults.apply(..., refit=False)`) with asymmetric `p80` and `p95` confidence intervals, driver contributions, rolling backtest accuracy, and optional what-if overrides.

| Field | Type & Default | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `vessel_class` | `Literal` (`"Supramax"`) | `"Handysize" \| "Supramax" \| "Panamax" \| "Capesize"` | Target dry-bulk vessel class |
| `horizon_days` | `Literal` (`90`) | `30 \| 90 \| 180` | Forecast horizon in days |
| `history_days` | `int` (`180`) | `30 <= history_days <= 1095` | Historical window returned |
| `scenario` | `dict[str, float] \| null` (`null`) | Keys: `bdi`, `bunker`, `coal`, `iron_ore`, `usdinr`, `monsoon` | What-if overrides in natural units |

```json
{
  "vessel_class": "Panamax",
  "horizon_days": 90,
  "history_days": 180,
  "scenario": {
    "bunker": 720.0,
    "coal": 135.0
  }
}
```

<details>
<summary><b>Sample 200 OK Response (`ForecastResponse`)</b></summary>

```json
{
  "vessel_class": "Panamax",
  "unit": "USD/tonne",
  "history": [
    {"date": "2026-05-01", "value": 14.21},
    {"date": "2026-05-02", "value": 14.35}
  ],
  "forecast": [
    {"date": "2026-10-29", "value": 14.88},
    {"date": "2026-10-30", "value": 14.92}
  ],
  "intervals": {
    "p80": [
      {"date": "2026-10-29", "lower": 13.95, "upper": 15.87}
    ],
    "p95": [
      {"date": "2026-10-29", "lower": 13.48, "upper": 16.42}
    ]
  },
  "drivers": [
    {
      "feature": "Bunker price (VLSFO Singapore)",
      "key": "log_bunker",
      "coefficient": 0.1421,
      "contribution": 0.642
    },
    {
      "feature": "Annual seasonality",
      "key": "seasonality",
      "coefficient": null,
      "contribution": -0.215
    }
  ],
  "accuracy": {
    "mape": 6.842,
    "rmse": 1.124,
    "folds": 4,
    "horizon_days": 90,
    "backtest": "rolling-origin-4fold"
  },
  "as_of": "2026-10-28T16:50:00+00:00",
  "sources_stale": [],
  "model": "sarimax",
  "notes": [
    "What-if applied: {'bunker': 720.0, 'coal': 135.0}",
    "log_bdi excluded from this class's regressors: it derives the target"
  ]
}
```

</details>

> [!TIP]
> If a model pickle is missing for `vessel_class`, `/api/forecast` still returns `200 OK` with `"model": "naive-fallback"` (random-walk intervals widening with $\sqrt{t}$) and an explanatory note. Returns `503 Service Unavailable` only if `cache.db` has zero observations for the class. Baseline requests also persist matured checkpoint rows in `forecast_snapshots` and return current exogenous driver levels in `driver_baselines`.

### `GET /api/forecast/accuracy`

Evaluates rolling-origin SARIMAX predictions against observed actuals and a persistence baseline at `horizon_days` (`30`, `90`, or `180`), joining any matured entries from `forecast_snapshots`.

| Query Parameter | Type & Default | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `vessel_class` | `VesselClassName` (`"Supramax"`) | `"Handysize" \| "Supramax" \| "Panamax" \| "Capesize"` | Target dry-bulk vessel class |
| `horizon_days` | `int` (`30`) | `30`, `90`, or `180` | Forecast evaluation horizon in days |

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

### `POST /api/contract`

Prices a multi-voyage bulk cargo import programme across **Spot**, **Consecutive Voyage Charter (CVC)**, and **Period Time Charter (`ptc`)**, spacing voyage departures by the resolved berth and lighterage turnaround time.

```json
{
  "load_port_id": "newcastle",
  "discharge_port_id": "paradip",
  "commodity": "thermal_coal",
  "vessel_class": "Supramax",
  "cargo_tonnes": 55000,
  "num_voyages": 4,
  "bunker_price_usd": 620.0,
  "demurrage_usd_per_day": 22000.0,
  "cvc_discount_pct": 5.0
}
```

<details>
<summary><b>Sample 200 OK Response (`ContractResponse`)</b></summary>

```json
{
  "route": "Newcastle -> Paradip",
  "vessel_class": "Supramax",
  "num_voyages": 4,
  "spot_total_cr": 36.42,
  "cvc_total_cr": 34.18,
  "delta_cr": 2.24,
  "break_even_usd_per_t": 15.12,
  "prob_spot_wins": 0.284,
  "locked_rate_usd_per_t": 15.05,
  "market_rate_usd_per_t": 15.84,
  "forecast_avg_usd_per_t": 16.21,
  "line_items": [
    {"label": "Base Ocean Freight", "spot_cr": 31.54, "cvc_cr": 29.30, "note": "5.0% CVC volume discount"},
    {"label": "Bunker Adjustment (BAF)", "spot_cr": 0.84, "cvc_cr": 0.59, "note": "70% BAF hedge under CVC"},
    {"label": "Port & Berth Dues", "spot_cr": 2.41, "cvc_cr": 2.41, "note": null},
    {"label": "Pre-Berthing Demurrage", "spot_cr": 1.63, "cvc_cr": 1.88, "note": "45% queue reduction under CVC stem"}
  ],
  "lighterage_tonnes": 0.0,
  "blocked_reason": null,
  "berth": {
    "berth_id": "PAR-CQ1",
    "berth_name": "Central Quay 1",
    "outcome": "ACCEPT_ALL_TIDE"
  },
  "ptc": {
    "total_cr": 35.10,
    "daily_hire_usd": 14200.0,
    "charter_days": 114.2
  },
  "cheapest_structure": "cvc",
  "voyages": [],
  "headline": "CVC saves ₹2.24 Cr across 4 voyages (break-even spot rate: $15.12/t)",
  "as_of": "2026-10-28T16:50:00+00:00",
  "sources_stale": []
}
```

</details>

### `POST /api/contract/multiport`

Evaluates splitting a single cargo parcel across two discharge ports (for example, discharging part cargo at deep-water **Gangavaram** so the lightened vessel enters shallow-draft **Haldia** without barge lighterage). Returns single-port vs. two-port split cost breakdowns, optimal split tonnage, resulting arrival draft at port 2, and net savings in USD and `₹ Crore`.

```json
{
  "load_port_id": "newcastle",
  "discharge_port_ids": ["gangavaram", "haldia"],
  "vessel_class": "Panamax",
  "commodity": "thermal_coal",
  "total_tonnes": 72000,
  "demurrage_usd_per_day": 22000.0
}
```

### `GET /api/ports/catalog` and `POST /api/evaluate`

Compatibility endpoints backing `Evaluate.tsx` and `Map.tsx` using uppercase port and vessel codes (`PPA`, `VIZAG`, `GANGAVARAM`, `GOPALPUR`, `DHAMRA`, `HALDIA`, `HAY_POINT`, `NEWCASTLE`, `TABONEO`, `MAPUTO`, `BALTIMORE`, and `HANDYSIZE`–`CAPESIZE`). Returns `is_cvc_favorable`, `spot_total_usd`, `cvc_total_usd`, `base_case_delta_cr`, `breakeven_spot_rate`, `breakeven_probability_pct`, `p10_rates`/`p50_rates`/`p90_rates`, per-voyage breakdowns, and `lighterage_plan`.

```json
{
  "cargo_tonnage": 75000,
  "origin_code": "NEWCASTLE",
  "destination_code": "PPA",
  "vessel_code": "PANAMAX",
  "num_voyages": 4,
  "cvc_discount_pct": 5.0
}
```

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Alerts, Time-Series and Data Health Endpoints

### `GET /api/series` and `GET /api/series/metrics`

Queries cached time-series observations from `cache.db` (or lists all metric names grouped by adapter namespace via `/api/series/metrics`).

| Query Param | Type & Default | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `metrics` | `str \| null` (`null`) | Max `40` names | Comma-separated metric IDs (e.g., `baltic.bdi,bunker.vlsfo.singapore`) |
| `prefix` | `str \| null` (`null`) | Optional | Namespace prefix filter (e.g., `congestion` or `freight.rate`) |
| `days` | `int` (`365`) | `1` to `1825` | Lookback window in days |
| `latest_only` | `bool` (`false`) | Boolean | Return only the latest observation per metric |

```http
GET /api/series?metrics=baltic.bdi,macro.usdinr&days=30&latest_only=true
```

<details>
<summary><b>Sample 200 OK Response (`SeriesResponse`)</b></summary>

```json
{
  "as_of": "2026-10-28T16:50:00+00:00",
  "sources_stale": [],
  "requested": ["baltic.bdi", "macro.usdinr"],
  "missing": [],
  "series": {
    "baltic.bdi": {
      "source": "tradingeconomics:BDIY:IND",
      "adapter": "baltic",
      "is_proxy": true,
      "points": [{"date": "2026-10-28", "value": 1582.0}]
    },
    "macro.usdinr": {
      "source": "fred:DEXINUS",
      "adapter": "macro",
      "is_proxy": false,
      "points": [{"date": "2026-10-28", "value": 88.4}]
    }
  }
}
```

</details>

### `GET /api/alerts`

Detects statistical market and bunker spikes (`|z| >= z_threshold` or 5-day change exceeding `pct_threshold`), port anchorage congestion queues, and Bay of Bengal weather disruptions from `cache.db`.

| Query Parameter | Type & Default | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `z_threshold` | `float` (`2.0`) | `1.0 <= z_threshold <= 5.0` | Minimum absolute 60-day z-score to raise an alert |
| `pct_threshold` | `float` (`8.0`) | `1.0 <= pct_threshold <= 50.0` | Minimum absolute 5-day percentage shift to raise an alert |

### `GET /api/data/status`, `POST /api/data/refresh` and `POST /api/data/upload`

- `GET /api/data/status`: Reports per-adapter freshness, `is_stale`, `is_proxy`, and startup validation warnings.
- `POST /api/data/refresh`: Runs an immediate synchronous `ingest.refresh_all()` across all adapters.
- `POST /api/data/upload`: Validates (and optionally ingests when `dry_run: false`) user-uploaded CSV data in `metric_series` (`date,metric,value`) or `bunker_vlsfo` (`date,port,grade,price_usd_per_t`) format, returning row-level validation errors (`errors`), `schema_detected`, and `derived_rates_updated`.

<details>
<summary><b>Sample 200 OK Response (`DataStatusResponse`)</b></summary>

```json
{
  "as_of": "2026-10-28T16:50:00+00:00",
  "offline_mode": false,
  "stale_after_minutes": 180,
  "snapshot_provenance": "synthetic-calibrated",
  "sources": [
    {
      "source": "baltic",
      "last_fetched": "2026-10-28T16:00:00+00:00",
      "last_success": "2026-10-28T16:00:00+00:00",
      "is_stale": true,
      "age_minutes": 50.0,
      "row_count": 1095,
      "error": null,
      "is_proxy": true,
      "source_label": "TradingEconomics BDIY:IND (CFD proxy)",
      "notes": []
    }
  ]
}
```

</details>

<p align="right"><a href="#readme-top">↑ Back to top</a></p>
