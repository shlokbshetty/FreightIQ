---
name: Feature Request
about: Propose a new econometric feature, port/berth coverage expansion, chartering structure, or UI enhancement
title: '[FEAT] '
labels: ['enhancement']
assignees: ''
---

## Problem Statement

Describe the dry-bulk chartering, port feasibility, or freight forecasting problem this feature addresses.

## Proposed Solution

- **Backend / Quantitative Impact**: Does this touch `backend/models/project.py`, `backend/app/costing.py`, `backend/data/ports/resolver.py`, or add a `SourceAdapter`?
- **API & Frontend Impact**: Which FastAPI routers (`backend/app/routers/`) and React views (`src/pages/`) will expose or display this?
- **Data Provenance**: If adding berths, anchorages, or market feeds, what is the authoritative `source_url`, and is it a direct series or proxy (`is_proxy`)?

## Alternatives Considered

Describe any alternative modeling approaches or UI workflows considered and why this design is preferred.

## Additional Context

Include relevant equations, port circulars, or sample payloads.
