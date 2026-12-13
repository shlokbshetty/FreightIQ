# Support and Troubleshooting

Need help setting up **FreightIQ**, training SARIMAX models, or diagnosing cached market feeds? Start with the documentation channels and FAQs below.

## Support Channels

| Channel                | Best For                                                  | Reference                                                                                                         |
| :--------------------- | :-------------------------------------------------------- | :---------------------------------------------------------------------------------------------------------------- |
| **Documentation Hub**  | Guided index across architecture, API, and developer docs | [docs/README.md](docs/README.md)                                                                                  |
| **GitHub Issues**      | Reproducible bugs, berth updates, and feature requests    | [Bug Report](.github/ISSUE_TEMPLATE/bug_report.md) · [Feature Request](.github/ISSUE_TEMPLATE/feature_request.md) |
| **Architecture & API** | SARIMAX math, berth cascade, and REST contracts           | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · [docs/API.md](docs/API.md)                                         |
| **Port Provenance**    | Verifying East Coast India port authority references      | [backend/data/ports/PROVENANCE.md](backend/data/ports/PROVENANCE.md)                                              |
| **Developer Guide**    | Local setup, snapshot scripts, and test commands          | [DEVELOPMENT.md](DEVELOPMENT.md)                                                                                  |

## Issue Tracker Labels

- `bug`: Incorrect calculation, API error, or UI rendering defect.
- `enhancement`: New analytical feature, chart, or chartering structure.
- `domain:sarimax-forecast`: `backend/models/project.py`, `train.py`, or `/api/forecast` issues.
- `domain:berth-resolver`: `backend/data/ports/resolver.py`, `berths.csv`, or `/api/match` issues.
- `domain:costing-cvc`: `backend/app/costing.py`, `/api/contract`, `/api/evaluate`, or `src/lib/cvcEngine.ts`.
- `domain:ingestion-cache`: `backend/data/adapters/`, `cache.py`, `snapshot.json`, or `/api/data/status`.
- `domain:frontend-ui`: React 19 views (`src/pages/`), `useApiResource`, or Leaflet/Recharts components.

## Frequently Asked Questions

<details open>
<summary><b>Why does `pip install -r requirements.txt` fail or compile from source?</b></summary>

You are likely running Python 3.14, where pre-built `statsmodels` or `pandas` wheels may not be published yet. Use **CPython 3.11, 3.12, or 3.13** (or install `uv`, which `./run.sh` uses to provision Python 3.12 automatically).

</details>

<details>
<summary><b>Why does `/api/data/status` report `"is_stale": true` after a fresh clone?</b></summary>

By design, `backend/data/snapshot.json` seeds `cache.db` on startup without making outbound network calls (`FREIGHTIQ_REFRESH_ON_STARTUP` defaults to `False`). Seeded rows preserve the snapshot timestamp and are flagged `is_stale: true` until the hourly scheduler runs or you trigger `POST /api/data/refresh` (or run `python scripts/refresh_snapshot.py`).

</details>

<details>
<summary><b>Why does `/api/forecast` return `"model": "naive-fallback"`?</b></summary>

Model pickles (`backend/models/sarimax_<class>.pkl`) are git-ignored so binary blobs are not tracked in Git. Run `cd backend && python train.py` (or `./run.sh --retrain`) and restart FastAPI to serve full SARIMAX projections.

</details>

<details>
<summary><b>How do I verify 100% offline operation or free stuck ports (`8000` / `5173`)?</b></summary>

Run `./run.sh --offline` (or `FREIGHTIQ_OFFLINE=1 uvicorn app.main:app --port 8000`) to block all outbound HTTP calls while continuing to serve from `cache.db` and `snapshot.json`. To terminate lingering listeners on ports `8000` and `5173`, run `./run.sh --stop`.

</details>
