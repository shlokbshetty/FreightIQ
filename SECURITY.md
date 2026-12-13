# Security Policy

## Supported Versions

| Version          | FastAPI Backend            | React / TypeScript Client   | Supported |
| :--------------- | :------------------------- | :-------------------------- | :-------- |
| `0.2.x` (`main`) | `0.2.0` (Python 3.11–3.13) | React `19.2.8` / TS `6.0.2` | ✅ Yes    |
| `< 0.2.0`        | `0.1.x`                    | `< 19.2`                    | ❌ No     |

## Security Architecture and Controls

- **Zero Required Credentials**: FreightIQ runs without third-party API keys; optional overrides (`FRED_API_KEY`, `TRADINGECONOMICS_KEY`) are read from environment variables in `backend/app/config.py` and never committed.
- **Parameterized SQLite Queries**: `backend/data/cache.py` uses bound `?` parameters across all reads and writes to `cache.db`.
- **Strict Pydantic v2 Boundaries**: `backend/app/schemas.py` enforces numeric bounds (`gt`, `le`, `ge`), literal enums, and query limits (`MAX_METRICS = 40`, `MAX_POINTS_PER_METRIC = 2000`).
- **Explicit CORS Allowlist**: `backend/app/main.py` restricts origins to `FREIGHTIQ_CORS_ORIGINS` (`http://localhost:5173,http://localhost:5174` by default) for `GET`, `POST`, and `OPTIONS`.
- **Local Model Pickles Only**: `sarimax_<class>.pkl` files are git-ignored and generated locally via `backend/train.py`. Never load untrusted `.pkl` or `.joblib` files from external sources.

## Reporting a Vulnerability

> [!CAUTION]
> **Do not report security vulnerabilities through public GitHub issues, discussions, or pull requests.**

If you discover a vulnerability in FreightIQ:

1. Submit a confidential report via GitHub's [Private Vulnerability Reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing/privately-reporting-a-security-vulnerability) advisory tab on this repository, or email **shettyshlok87@gmail.com**.
2. Include the affected component (`backend/app/routers/`, `backend/data/cache.py`, `src/lib/api.ts`, etc.), a minimal reproduction payload or script, and an impact assessment.

## Response Timeline

| Milestone                  | Target SLA             | Action                                                                   |
| :------------------------- | :--------------------- | :----------------------------------------------------------------------- |
| **Initial Acknowledgment** | Within 48 hours        | Confirm receipt of the private report                                    |
| **Triage & Reproduction**  | Within 5 business days | Validate severity, scope, and affected versions                          |
| **Remediation & Patch**    | Within 14 days         | Develop, test, and merge a fix to `main`                                 |
| **Public Disclosure**      | Post-release           | Publish advisory and credit the reporter in [CHANGELOG.md](CHANGELOG.md) |
