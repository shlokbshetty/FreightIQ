---
name: Bug Report
about: Report a bug in SARIMAX forecasting, berth resolution, Spot/CVC costing, data ingestion, or the React UI
title: '[BUG] '
labels: ['bug']
assignees: ''
---

## Bug Summary

Describe the issue clearly and note which FreightIQ subsystem is affected (`SARIMAX /api/forecast`, `Berth Resolver /api/match`, `Costing /api/contract`, `Adapter Ingestion /api/data/status`, or `React Dashboard`).

## Steps to Reproduce

1. Start the stack (`./run.sh` or `uvicorn` + `vite`)
2. Send a request to endpoint `'...'` or navigate to `'...'`
3. Use input parameters `'...'` (e.g., `vessel_class="Panamax"`, `discharge_port_id="haldia"`, `cargo_tonnes=52000`)
4. Observe the unexpected output or error.

## Expected Behavior

Describe the expected forecast, berth outcome (`ACCEPT_ALL_TIDE`, `ACCEPT_HIGH_TIDE_ONLY`, `REJECT`), cost calculation, or UI state.

## Actual Behavior

Describe what happened, including HTTP status codes, JSON responses, or console/Uvicorn log lines.

## Logs and Payloads

```text
Paste relevant request/response payloads or tracebacks from .run-logs/api.log here.
```

## Environment

- **OS**: (e.g., Windows 11 / Ubuntu 24.04 / macOS)
- **Python Version**: (e.g., CPython 3.12.6)
- **Node.js Version**: (e.g., v20.14.0)
- **Mode**: (Online / `FREIGHTIQ_OFFLINE=1` / Static Frontend Fallback)
