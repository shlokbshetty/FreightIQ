# Berth Data Provenance

> [!WARNING]
> **Verify numbers before fixing cargo.** Berth dimensions in `berths.csv` and `lighterage_nodes.csv` were compiled from public port-authority material rather than transcribed from a single authoritative tariff sheet. They are indicative and internally consistent for modeling, **not** verified commercial data.

Always verify declared drafts against the terminal operator's current notice before quoting figures in a fixture note or recap. Every row includes `source_url` and `source_date`, which flow through `/api/ports` and `/api/match` into the UI.

## Authoritative Port Sources

| Port | Verify Against |
| :--- | :--- |
| **Paradip** | Paradip Port Authority — port facilities and vessel-related particulars |
| **Visakhapatnam** | Visakhapatnam Port Authority — inner and outer harbour berth particulars |
| **Gangavaram** | Adani Gangavaram Port — berth specifications |
| **Dhamra** | Adani Dhamra Port — berth specifications |
| **Gopalpur** | Gopalpur Ports Limited — berth specifications |
| **Haldia** | Syama Prasad Mookerjee Port Kolkata — Haldia Dock Complex particulars |
| **Sandheads & Sagar** | SMP Kolkata — pilotage and anchorage notices |

Declared drafts change frequently due to dredging and siltation; treat `berths.csv` as perishable reference data.

## Column Semantics

- **`draft_max_m`**: Permissible arrival and sailing draft **at all states of tide**. Vessels within this limit plus `UKC_MARGIN_M` (`0.4 m`) berth on arrival (`ACCEPT_ALL_TIDE`).
- **`tide_required_m`**: Additional draft permitted inside a high-water window (`draft_max_on_tide_m = draft_max_m + tide_required_m`). Vessels in this band receive `ACCEPT_HIGH_TIDE_ONLY`, which prices `0.5` days of tidal waiting into `CallEconomics`.

## Sagar, Sandheads, and Visakhapatnam Modeling

- **Sagar and Sandheads (`lighterage_nodes.csv`)**: Intentionally excluded from `berths.csv` because they are offshore anchorages rather than discharge berths. Modeling an anchorage as a berth would falsely accept vessels that cannot berth alongside.
- **Visakhapatnam Basins (`berths.csv`)**: Modeled in one table without a separate `basin` column—outer harbour berths (~18 m) handle iron ore and coking coal, while inner harbour berths (~14.5 m) handle thermal coal, fertilizer, and general cargo. The commodity list and draft already uniquely select the basin without introducing a second source of truth.
