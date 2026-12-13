# Product Roadmap

Planned engineering, econometric, and operational milestones for **FreightIQ** (`SIH_Freight-Forecasting`).

## Short-Term Milestones (v0.3)

### 1. Retire Parallel Static Tables in Favor of `/api/ports` Fallback Only

- **Current State**: Core pages use `useApiResource` and `evaluateApi` to call FastAPI endpoints, while `src/data/ports.ts`, `src/data/vessels.ts`, and `src/lib/cvcEngine.ts` still mirror reference structures alongside `src/lib/fallbacks.ts`.
- **Target**: Consolidate client-side offline tables into a single typed fallback snapshot generated from `backend/app/reference.py` and `berths.csv` so reference constants never drift.

### 2. Automated CI Guard for `OWN_DRIVER` vs. `CLASS_DRIVERS`

- **Current State**: `backend/models/project.py` (`OWN_DRIVER`) and `backend/data/ingest.py` (`CLASS_DRIVERS`) are coupled by convention.
- **Target**: Enforce 1-to-1 alignment via a dedicated assertion in `backend/tests/test_invariants.py`.

### 3. Interactive Two-Port Split Map Overlay

- **Current State**: `POST /api/contract/multiport` and `ContractComparison.tsx` already compute two-port cargo splits (e.g., Gangavaram + Haldia).
- **Target**: Add an interactive split-tonnage slider and port-to-port draft reduction overlay inside `Map.tsx` comparing coastal top-off calls against Sandheads barge lighterage.

## Medium-Term Milestones (v0.4)

### 4. Hybrid Ensemble: Log-SARIMAX + Quantile Gradient Boosting

Combine the exogenous scenario interpretability of `backend/models/project.py` (SARIMAX) with route-level non-linear quantile models (`p10`/`p50`/`p90` `.joblib` models in `data/historical/models/` and `engine/ml_forecaster.py`) using inverse-variance stacking.

### 5. Licensed Baltic & Live AIS Stream Connectors

Extend `BalticAdapter`, `BunkerAdapter`, and `AISAdapter` to support authenticated Baltic Exchange, Argus/Platts bunker, and Indian Ocean AIS feeds without altering downstream cache schemas.

## Long-Term Milestones (v1.0+)

### 6. Fleet-Wide MILP Stemming and Laycan Scheduler

Extend single-programme evaluation into a multi-vessel, multi-cargo Mixed-Integer Linear Program (MILP) that jointly schedules laycans across East Coast steel mills and thermal power plants while minimizing aggregate demurrage and ballast days.
