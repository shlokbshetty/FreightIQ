## Description

Summarize the changes introduced in this Pull Request and specify the affected subsystem(s):

- FastAPI Routers (`backend/app/routers/`)
- SARIMAX Projection Engine (`backend/models/project.py`)
- Berth & Lighterage Resolver (`backend/data/ports/resolver.py`)
- Voyage Costing / CVC (`backend/app/costing.py`)
- Ingestion Adapters & SQLite Cache (`backend/data/`)
- React 19 Command Deck (`src/`)
- Documentation & Diagrams (`docs/`)

## Related Issues

- Closes #

## Type of Change

- [ ] `feat`: New feature or endpoint
- [ ] `fix`: Bug fix in econometrics, berth physics, costing, or UI
- [ ] `refactor`: Internal restructuring without behavioral changes
- [ ] `data`: Berth table (`berths.csv`), lighterage (`lighterage_nodes.csv`), or snapshot (`snapshot.json`) update
- [ ] `test`: Addition or update of `pytest` / `hypothesis` test suites
- [ ] `docs`: Documentation or architecture diagram updates
- [ ] `Breaking Change`: Alters existing API contracts or schemas

## Verification

- [ ] `cd backend && pytest tests -q` passes
- [ ] `pytest tests -q` passes (Hypothesis invariants)
- [ ] `npm run lint` (`oxlint`) passes with zero errors
- [ ] `npm run build` (`tsc -b && vite build`) compiles cleanly
- [ ] Offline mode (`FREIGHTIQ_OFFLINE=1`) verified without outbound network calls

## Self-Review Checklist

- [ ] No network calls or `fit()` calls were introduced into FastAPI request handlers.
- [ ] `OWN_DRIVER` (`backend/models/project.py`) and `CLASS_DRIVERS` (`backend/data/ingest.py`) remain synchronized.
- [ ] Any updates to `berths.csv` or `lighterage_nodes.csv` include `source_url` and `source_date` provenance.
- [ ] Documentation (`README.md`, `docs/ARCHITECTURE.md`, `docs/API.md`, `CHANGELOG.md`) and diagrams (`npm run docs:diagrams`) are updated if applicable.
