#!/usr/bin/env python3
"""Generate themed light and dark SVG architecture diagrams for FreightIQ.

Reads diagram specs aligned with ``docs/diagrams/src/*.mmd`` and writes clean,
self-hosted, laptop-readable SVG diagrams to ``docs/diagrams/`` using only the
Python standard library.
"""

from __future__ import annotations

import html
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "docs" / "diagrams"

FONT_UI = '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif'
FONT_MONO = '"SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace'

THEMES = {
    "light": {
        "bg": "#f0f4f8",
        "frame_border": "#d0d7de",
        "group_bg": "#ffffff",
        "group_header": "#f5f7fa",
        "node_bg": "#f8fafc",
        "node_border": "#cbd5e1",
        "text": "#111827",
        "muted": "#4b5563",
        "arrow": "#64748b",
        "label_bg": "#f0f4f8",
        "label_border": "#d0d7de",
        "copper": "#9d5d2b",
        "copper_bg": "#fdf6f0",
        "blue": "#2563eb",
        "blue_bg": "#eff6ff",
        "green": "#127a46",
        "green_bg": "#ecfdf5",
        "amber": "#96620a",
        "amber_bg": "#fffbeb",
        "violet": "#6d28d9",
        "violet_bg": "#f5f3ff",
        "red": "#c0392b",
        "red_bg": "#fef2f2",
    },
    "dark": {
        "bg": "#0d1117",
        "frame_border": "#30363d",
        "group_bg": "#161b22",
        "group_header": "#1c2127",
        "node_bg": "#21262d",
        "node_border": "#30363d",
        "text": "#e8edf2",
        "muted": "#9aa3b0",
        "arrow": "#8b949e",
        "label_bg": "#161b22",
        "label_border": "#30363d",
        "copper": "#c87941",
        "copper_bg": "#2b1e16",
        "blue": "#5b9cf6",
        "blue_bg": "#17253d",
        "green": "#3ddc84",
        "green_bg": "#12291e",
        "amber": "#f0a500",
        "amber_bg": "#2d220d",
        "violet": "#a78bfa",
        "violet_bg": "#241b3d",
        "red": "#e05c5c",
        "red_bg": "#331818",
    },
}


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


def _svg_header(width: int, height: int, title: str, desc: str, t: dict[str, str], theme_name: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" role="img" aria-labelledby="dg-title dg-desc">',
        f'  <title id="dg-title">{_esc(title)}</title>',
        f'  <desc id="dg-desc">{_esc(desc)}</desc>',
        "  <defs>",
        f'    <marker id="arrow-{theme_name}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">',
        f'      <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="{t["arrow"]}"/>',
        "    </marker>",
        f'    <marker id="arrow-accent-{theme_name}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">',
        f'      <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="{t["copper"]}"/>',
        "    </marker>",
        "  </defs>",
        "  <style>",
        f"    .tier-title {{ font-family: {FONT_UI}; font-size: 13px; font-weight: 700; letter-spacing: 0.6px; }}",
        f"    .node-title {{ font-family: {FONT_UI}; font-size: 15px; font-weight: 700; fill: {t['text']}; }}",
        f"    .node-sub {{ font-family: {FONT_UI}; font-size: 13px; font-weight: 400; fill: {t['muted']}; }}",
        f"    .edge-label {{ font-family: {FONT_UI}; font-size: 12.5px; font-weight: 600; fill: {t['muted']}; }}",
        f"    .badge-text {{ font-family: {FONT_MONO}; font-size: 12px; font-weight: 600; }}",
        "  </style>",
        f'  <rect x="4" y="4" width="{width - 8}" height="{height - 8}" rx="16" fill="{t["bg"]}" stroke="{t["frame_border"]}" stroke-width="1.5"/>',
    ]


def _group_box(
    x: int, y: int, w: int, h: int, title: str, badge: str, accent_key: str, t: dict[str, str]
) -> list[str]:
    accent = t[accent_key]
    accent_bg = t[f"{accent_key}_bg"]
    badge_w = max(84, len(badge) * 8 + 20)
    return [
        f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{t["group_bg"]}" stroke="{t["frame_border"]}" stroke-width="1.3"/>',
        f'  <path d="M {x} {y + 14} Q {x} {y} {x + 14} {y} L {x + w - 14} {y} Q {x + w} {y} {x + w} {y + 14} L {x + w} {y + 40} L {x} {y + 40} Z" fill="{t["group_header"]}"/>',
        f'  <line x1="{x}" y1="{y + 40}" x2="{x + w}" y2="{y + 40}" stroke="{t["frame_border"]}" stroke-width="1"/>',
        f'  <circle cx="{x + 20}" cy="{y + 20}" r="5" fill="{accent}"/>',
        f'  <text x="{x + 34}" y="{y + 25}" class="tier-title" fill="{t["text"]}">{_esc(title)}</text>',
        f'  <rect x="{x + w - badge_w - 14}" y="{y + 8}" width="{badge_w}" height="24" rx="12" fill="{accent_bg}" stroke="{accent}" stroke-opacity="0.45" stroke-width="1"/>',
        f'  <text x="{x + w - badge_w / 2 - 14:.1f}" y="{y + 24}" text-anchor="middle" class="badge-text" fill="{accent}">{_esc(badge)}</text>',
    ]


def _node_card(
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    line1: str,
    line2: str,
    accent_key: str,
    t: dict[str, str],
) -> list[str]:
    accent = t[accent_key]
    cx = x + w / 2
    lines = [
        f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{t["node_bg"]}" stroke="{t["node_border"]}" stroke-width="1.3"/>',
        f'  <rect x="{x}" y="{y}" width="5" height="{h}" rx="2.5" fill="{accent}"/>',
        f'  <text x="{cx:.1f}" y="{y + 27}" text-anchor="middle" class="node-title">{_esc(title)}</text>',
        f'  <text x="{cx:.1f}" y="{y + 49}" text-anchor="middle" class="node-sub">{_esc(line1)}</text>',
    ]
    if line2:
        lines.append(f'  <text x="{cx:.1f}" y="{y + 68}" text-anchor="middle" class="node-sub">{_esc(line2)}</text>')
    return lines


def _edge(
    path_d: str,
    theme_name: str,
    t: dict[str, str],
    label: str = "",
    lx: float = 0,
    ly: float = 0,
    accent: bool = False,
    dashed: bool = False,
) -> list[str]:
    stroke = t["copper"] if accent else t["arrow"]
    marker = f"url(#arrow-accent-{theme_name})" if accent else f"url(#arrow-{theme_name})"
    dash_attr = ' stroke-dasharray="6 4"' if dashed else ""
    parts = [
        f'  <path d="{path_d}" fill="none" stroke="{stroke}" stroke-width="1.8"{dash_attr} marker-end="{marker}"/>'
    ]
    if label:
        lw = max(72, len(label) * 7.4 + 18)
        parts.extend([
            f'  <rect x="{lx - lw / 2:.1f}" y="{ly - 12:.1f}" width="{lw:.1f}" height="22" rx="6" fill="{t["label_bg"]}" stroke="{t["label_border"]}" stroke-width="1"/>',
            f'  <text x="{lx:.1f}" y="{ly + 3.5:.1f}" text-anchor="middle" class="edge-label">{_esc(label)}</text>',
        ])
    return parts


def render_system_overview(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 1160, 720
    lines = _svg_header(
        w,
        h,
        "FreightIQ System Architecture Overview",
        "Four-tier architecture showing React 19 UI, FastAPI Gateway, Quantitative and Hydrographic Engines, and Offline-First SQLite Cache.",
        t,
        theme_name,
    )

    # Tier 1: Client
    lines += _group_box(36, 28, 1088, 138, "1. CLIENT TIER — MARITIME COMMAND DECK", "src/ (:5173)", "blue", t)
    lines += _node_card(60, 80, 324, 72, "React 19 Operational Views", "10 pages (Forecast, Matcher, Contract, Map)", "Recharts 3.10 + React-Leaflet 5.0", "blue", t)
    lines += _node_card(418, 80, 324, 72, "API Client & Hook Layer", "useApiResource + evaluateApi", "8,000 ms AbortController deadline", "blue", t)
    lines += _node_card(776, 80, 324, 72, "Deterministic Client Fallback", "src/lib/fallbacks.ts + ConnectionBadge", "Seamless offline UI when API unreachable", "amber", t)

    # Tier 2: API Gateway
    lines += _group_box(36, 206, 1088, 134, "2. API GATEWAY — ZERO-NETWORK REQUEST PATH", "backend/app/ (:8000)", "copper", t)
    lines += _node_card(60, 256, 512, 70, "7 Modular FastAPI Routers", "ports · match · forecast · contract · evaluate · series · status", "Async ASGI endpoints with OpenAPI / Swagger UI", "copper", t)
    lines += _node_card(588, 256, 512, 70, "Pydantic v2 Contracts & AppState", "schemas.py + deps.py", "Strict input bounds & pre-loaded model bundles", "copper", t)

    # Tier 3: Engines
    lines += _group_box(36, 380, 1088, 140, "3. QUANTITATIVE & HYDROGRAPHIC ENGINES", "backend/models & app", "violet", t)
    lines += _node_card(60, 430, 324, 76, "Log-SARIMAX(1,1,1) Engine", "SARIMAXResults.apply(refit=False)", "Z-scored exog, p80/p95 bands, what-if hooks", "violet", t)
    lines += _node_card(418, 430, 324, 76, "Berth & Lighterage Resolver", "resolver.py (East Coast berths)", "All-tide, high-tide (+0.5d) & barge plans", "violet", t)
    lines += _node_card(776, 430, 324, 76, "Voyage Costing & Arbiter", "costing.py (Spot · CVC · PTC · Split)", "₹ Cr totals, break-even & P(Spot wins)", "violet", t)

    # Tier 4: Data & Ingestion
    lines += _group_box(36, 560, 1088, 134, "4. OFFLINE-FIRST DATA & BACKGROUND INGESTION", "backend/data/", "green", t)
    lines += _node_card(60, 610, 324, 70, "SQLite WAL Cache & Snapshot", "cache.db seeded from snapshot.json", "Zero-network cold boot & stale tracking", "green", t)
    lines += _node_card(418, 610, 324, 70, "Port & Berth Reference CSVs", "berths.csv (27) · lighterage_nodes.csv (2)", "Per-berth draft, LOA, beam & provenance", "green", t)
    lines += _node_card(776, 610, 324, 70, "APScheduler Source Adapters", "Yahoo · FRED · TradingEconomics · Open-Meteo", "60m background refresh via safe_fetch()", "amber", t)

    # Edges
    lines += _edge("M 384 116 L 418 116", theme_name, t)
    lines += _edge("M 742 116 L 776 116", theme_name, t, "8s timeout", 759, 100, dashed=True)
    lines += _edge("M 580 152 L 580 180 L 316 180 L 316 256", theme_name, t, "REST / JSON", 448, 180, accent=True)
    lines += _edge("M 572 291 L 588 291", theme_name, t)
    lines += _edge("M 700 326 L 700 356 L 222 356 L 222 430", theme_name, t)
    lines += _edge("M 844 326 L 844 356 L 580 356 L 580 430", theme_name, t)
    lines += _edge("M 938 326 L 938 430", theme_name, t)
    lines += _edge("M 222 506 L 222 610", theme_name, t, "Read cache", 222, 542)
    lines += _edge("M 580 506 L 580 610", theme_name, t, "Read berths", 580, 542)
    lines += _edge("M 776 468 L 742 468", theme_name, t)
    lines += _edge("M 776 645 L 384 645", theme_name, t, "Async 60m write", 580, 690, accent=True, dashed=True)

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def render_forecast_contract_flow(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 1160, 560
    lines = _svg_header(
        w,
        h,
        "FreightIQ Forecast and Charter Contract Evaluation Flow",
        "End-to-end data flow from background ingestion and SQLite cache through Kalman-filtered SARIMAX projections and berth resolution to Spot, CVC, and PTC pricing.",
        t,
        theme_name,
    )

    # Left column: Background ingestion
    lines += _group_box(32, 28, 300, 504, "1. BACKGROUND INGESTION", "Async Timer", "amber", t)
    lines += _node_card(54, 94, 256, 84, "Market & Weather Feeds", "Yahoo, FRED, TE, Open-Meteo", "SourceAdapter.safe_fetch()", "amber", t)
    lines += _node_card(54, 240, 256, 92, "SQLite WAL Observation Store", "backend/data/cache.db", "Cold-boot seed via snapshot.json", "green", t)
    lines += _node_card(54, 396, 256, 84, "Pre-Trained Model Pickles", "sarimax_<class>.pkl + metrics.json", "Fitted offline by train.py", "violet", t)

    # Middle column: Request path
    lines += _group_box(366, 28, 428, 504, "2. REQUEST PATH (ZERO NETWORK)", "FastAPI", "copper", t)
    lines += _node_card(390, 86, 380, 76, "POST /api/contract or /api/forecast", "Load/discharge port, commodity, parcel", "Validated by Pydantic v2 schemas", "copper", t)
    lines += _node_card(390, 206, 380, 84, "Zero-Refit SARIMAX Kalman Filter", "bundle.results.apply(refit=False)", "Outputs log-space mean, p80, p95 & drivers", "violet", t)
    lines += _node_card(390, 326, 380, 78, "Berth & Tide Resolution", "costing.plan_call() → resolve_berth()", "Discharge tpd, tide wait (+0.5d), lighterage", "blue", t)
    lines += _node_card(390, 434, 380, 76, "Departure-Spaced Rate Curve", "rates.build_rate_curve()", "Samples forecast at i × round_trip_days", "violet", t)

    # Right column: Evaluation
    lines += _group_box(828, 28, 300, 504, "3. CHARTER VERDICT", "costing.py", "green", t)
    lines += _node_card(850, 140, 256, 96, "3-Way Costing Engine", "Spot vs CVC vs Period TC", "BAF hedge (70%), queue cut (45%),", "green", t)
    lines += _node_card(850, 310, 256, 110, "Decision & Risk Metrics", "Spot/CVC/PTC totals in ₹ Crore", "Break-even $/t & P(Spot wins)", "copper", t)

    # Edges
    lines += _edge("M 182 178 L 182 240", theme_name, t, "60m write", 182, 208, dashed=True)
    lines += _edge("M 310 286 L 350 286 L 350 248 L 390 248", theme_name, t, "Series", 350, 266)
    lines += _edge("M 310 438 L 348 438 L 348 266 L 390 266", theme_name, t)
    lines += _edge("M 580 162 L 580 206", theme_name, t, "Class & horizon", 580, 184)
    lines += _edge("M 770 124 L 784 124 L 784 365 L 770 365", theme_name, t, "", 0, 0)
    lines += _edge("M 580 290 L 580 326", theme_name, t)
    lines += _edge("M 580 404 L 580 434", theme_name, t, "Turnaround", 648, 419)
    lines += _edge("M 770 472 L 808 472 L 808 188 L 850 188", theme_name, t, "Voyage rates", 808, 318, accent=True)
    lines += _edge("M 770 365 L 808 365 L 808 206 L 850 206", theme_name, t)
    lines += _edge("M 978 236 L 978 310", theme_name, t, "Correlated CDF", 978, 272, accent=True)

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def render_berth_cascade(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 1160, 560
    lines = _svg_header(
        w,
        h,
        "FreightIQ Berth and Lighterage Resolution Cascade",
        "Five-step berth compatibility cascade ordering commodity handling, LOA/beam geometry, all-tide draft, high-water tidal draft, and anchorage lighterage.",
        t,
        theme_name,
    )

    lines += _group_box(32, 28, 1096, 128, "1. VESSEL & PARCEL INPUTS", "schema.py + resolver.py", "blue", t)
    lines += _node_card(60, 76, 500, 68, "Parcel Draft Interpolation", "laden_draft_at_class(vessel_class, cargo_tonnes)", "Interpolates ballast-to-laden draft by utilisation", "blue", t)
    lines += _node_card(600, 76, 500, 68, "Under-Keel Clearance Margin", "required_draft = draft + UKC_MARGIN_M (0.4 m)", "Evaluated against every berth row in berths.csv", "blue", t)

    lines += _group_box(32, 184, 712, 348, "2. PHYSICAL FINALITY CASCADE (PER BERTH)", "Ordered Checks", "copper", t)
    lines += _node_card(60, 236, 304, 72, "Step 1 — Commodity Check", "berth.handles(commodity)", "No grab / conveyor → immediate REJECT", "copper", t)
    lines += _node_card(412, 236, 304, 72, "Step 2 — Hull Geometry", "LOA ≤ loa_max_m & Beam ≤ beam_max_m", "Cannot be lightered away → REJECT", "copper", t)
    lines += _node_card(60, 344, 304, 72, "Step 3 — All-Tide Draft", "required_draft ≤ draft_max_m", "Scored by headroom fit band (0.5–2.5 m)", "green", t)
    lines += _node_card(412, 344, 304, 72, "Step 4 — High-Water Window", "required_draft ≤ draft_max_on_tide_m", "Requires tidal window (+0.5d wait)", "amber", t)
    lines += _node_card(60, 444, 656, 72, "Step 5 — Anchorage Lighterage Check (e.g., Haldia via Sandheads / Sagar)", "Uses TONNES_PER_CM (38–108 t/cm) & lighterage_nodes.csv", "Computes barge trips, added days, and USD cost to reach onward berth", "violet", t)

    lines += _group_box(774, 184, 354, 348, "3. COMMERCIAL VERDICTS", "Outcome Enum", "green", t)
    lines += _node_card(798, 240, 306, 76, "ACCEPT_ALL_TIDE", "Berths immediately on arrival", "0.0 days tidal waiting", "green", t)
    lines += _node_card(798, 340, 306, 76, "ACCEPT_HIGH_TIDE_ONLY", "Workable only on high water", "Adds 0.5 days to CallEconomics", "amber", t)
    lines += _node_card(798, 440, 306, 76, "REJECT (+ LighteragePlan)", "Names binding physical constraint", "Includes costed Sandheads/Sagar plan", "red", t)

    # Edges
    lines += _edge("M 560 110 L 600 110", theme_name, t)
    lines += _edge("M 850 144 L 850 166 L 212 166 L 212 236", theme_name, t, "Evaluate berths", 520, 166)
    lines += _edge("M 364 272 L 412 272", theme_name, t, "Pass", 388, 256)
    lines += _edge("M 564 308 L 564 326 L 212 326 L 212 344", theme_name, t, "Pass", 388, 326)
    lines += _edge("M 364 380 L 412 380", theme_name, t, "Exceeds", 388, 364)
    lines += _edge("M 564 416 L 564 444", theme_name, t, "Exceeds tide", 622, 430)
    lines += _edge("M 364 364 L 748 364 L 748 278 L 798 278", theme_name, t, "Fits", 760, 294, accent=True)
    lines += _edge("M 716 380 L 798 380", theme_name, t, "Fits tide", 757, 364)
    lines += _edge("M 716 480 L 798 480", theme_name, t, "Plan", 757, 464)

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


DIAGRAMS = {
    "system-overview": render_system_overview,
    "forecast-contract-flow": render_forecast_contract_flow,
    "berth-resolution-cascade": render_berth_cascade,
}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, renderer in DIAGRAMS.items():
        for theme_name in ("light", "dark"):
            svg_text = renderer(theme_name)
            ET.fromstring(svg_text)  # Fail fast if XML is malformed
            out_path = OUT_DIR / f"{name}-{theme_name}.svg"
            out_path.write_text(svg_text, encoding="utf-8")
            size_kb = out_path.stat().st_size / 1024
            print(f"wrote {out_path.relative_to(ROOT)} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
