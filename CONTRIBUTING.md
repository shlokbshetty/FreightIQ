<a id="readme-top"></a>

# Contributing to FreightIQ

Thank you for contributing to **FreightIQ** (`SIH_Freight-Forecasting`). Follow these branching rules, commit standards, architectural invariants, and verification checks so every pull request lands cleanly.

<details open>
<summary><b>📑 Table of Contents</b></summary>

- [Branching Conventions](#branching-conventions)
- [Commit Message Format](#commit-message-format)
- [Architectural Invariants](#architectural-invariants)
- [Pre-Commit Verification](#pre-commit-verification)
- [Pull Request Lifecycle](#pull-request-lifecycle)

</details>

<br>

## Branching Conventions

Create branches off `main` using one of these prefixes:

| Prefix      | Purpose                                             | Example                               |
| :---------- | :-------------------------------------------------- | :------------------------------------ |
| `feat/`     | New forecasting features, endpoints, or UI screens  | `feat/multiport-split-optimiser`      |
| `fix/`      | Bug fixes in SARIMAX, berth physics, costing, or UI | `fix/haldia-lighterage-draft-margin`  |
| `chore/`    | Dependency updates, snapshot refreshes, or docs     | `chore/refresh-baseline-snapshot`     |
| `refactor/` | Internal restructuring with unchanged behavior      | `refactor/consolidate-berth-resolver` |
| `test/`     | Additional `pytest` or Hypothesis property tests    | `test/circularity-guard-invariant`    |

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Commit Message Format

Commits follow [Conventional Commits v1.0.0](https://www.conventionalcommits.org/):

```text
<type>(<scope>): <short imperative summary>

[optional body explaining quantitative or architectural rationale]

[optional footer(s): Closes #123, BREAKING CHANGE: ...]
```

- **Allowed Types**: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`
- **Common Scopes**: `forecast`, `berths`, `costing`, `ingest`, `cache`, `api`, `ui`, `evaluate`

<details>
<summary><b>Example Conventional Commits</b></summary>

- `feat(berths): distinguish ACCEPT_HIGH_TIDE_ONLY from ACCEPT_ALL_TIDE in resolver`
- `fix(forecast): standardise exogenous regressors before SARIMAX L-BFGS fit`
- `test(costing): verify CVC break-even monotonicity with Hypothesis`

</details>

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Architectural Invariants

> [!IMPORTANT]
> Preserve these four invariants on every backend or data contribution:

1. **Zero Network Calls on Request Path**: Never make outbound HTTP calls inside `backend/app/routers/`. New feeds must subclass `SourceAdapter` in `backend/data/adapters/` and write to `cache.db` via `ingest.refresh_all()`.
2. **No Model Fitting on Request Path**: Only `backend/train.py` calls `project.fit()`. Request handlers must use `SARIMAXResults.apply(..., refit=False)`.
3. **Synchronized Circularity Guard**: Keep `OWN_DRIVER` (`backend/models/project.py`) and `CLASS_DRIVERS` (`backend/data/ingest.py`) aligned so no vessel class regresses on its own target generator.
4. **Berth Provenance Required**: Every row added to `backend/data/ports/berths.csv` or `lighterage_nodes.csv` must include `source_url` and `source_date` and be noted in [backend/data/ports/PROVENANCE.md](backend/data/ports/PROVENANCE.md).

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Pre-Commit Verification

Run all automated test, lint, and build checks before opening a pull request:

```bash
# Unified test, lint, and build check
./run.sh --test

# Or run individual suites:
cd backend && pytest tests -q
pytest tests -q
npm run lint
npm run build
```

If you modify architecture diagrams under `docs/diagrams/src/`, regenerate both light and dark SVGs before committing:

```bash
npm run docs:diagrams
# or on Linux / macOS / Git Bash:
./scripts/render-diagrams.sh
```

<p align="right"><a href="#readme-top">↑ Back to top</a></p>

## Pull Request Lifecycle

1. Push your feature branch and open a Pull Request against `main`.
2. Fill out all sections of [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md).
3. Verify offline execution (`FREIGHTIQ_OFFLINE=1`) and client fallback rendering (`src/lib/fallbacks.ts`) remain intact.
4. Update [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/API.md](docs/API.md), and [CHANGELOG.md](CHANGELOG.md) when public behavior changes.

<p align="right"><a href="#readme-top">↑ Back to top</a></p>
