# Architectural Vision

## Mission Statement

India's steel mills, thermal power utilities, and fertilizer importers move dry-bulk cargo through East Coast ports (**Paradip, Visakhapatnam, Gangavaram, Dhamra, Gopalpur, and Haldia**). Chartering desks face three tightly coupled decisions on every stem:

1. **Where will the market rate move** over the next 30 to 180 days?
2. **Which berth can physically accept the vessel**—on all tides, on high water only, or only after costly anchorage lighterage at Sandheads/Sagar?
3. **Should the programme be fixed on Spot, locked into a Consecutive Voyage Charter (CVC), or hired on a Period Time Charter (PTC)?**

**FreightIQ** exists because **freight forecasting and berth physics cannot be solved in isolation**: a lower Capesize rate per tonne disappears if draft limits at Haldia or inner-harbour Visakhapatnam consume the margin in lighterage barges and tidal demurrage.

## Core Architectural Pillars

### Berth-Level Physics Over Port-Level Averages

Modeling a port as one headline draft hides real operational constraints. Ships call at specific quays with distinct drafts, lengths, beams, and grab equipment (`backend/data/ports/berths.csv`). FreightIQ resolves eligibility per berth and keeps `ACCEPT_ALL_TIDE`, `ACCEPT_HIGH_TIDE_ONLY`, and `REJECT` (with costed lighterage plans) commercially distinct.

### Econometric Honesty and Provenance Transparency

- **No Circular Regressors**: `OWN_DRIVER` drops each vessel class's generating proxy from its own regressors.
- **No Staircase Artifacts**: Sparse monthly series are time-interpolated (`_densify`) rather than forward-filled.
- **No Disguised Proxies or Stale Data**: Proxy feeds (`is_proxy=True`) and cached series (`is_stale=True`) flow transparently through `/api/data/status` to `DataOriginNotice`, and every berth carries `source_url` and `source_date` provenance.

### Zero-Failure Offline Resilience

Request handlers never touch the network. `cache.db` self-seeds from the committed `snapshot.json`, missing model pickles degrade to a labeled random walk (`naive-fallback`), and the React UI falls back to `src/lib/fallbacks.ts` whenever the API is unreachable.
