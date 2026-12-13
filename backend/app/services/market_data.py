"""Reference port data, cached series queries, and source freshness reporting."""

from __future__ import annotations

import csv
import io
import math
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from app import config, costing
from app.deps import AppState, utcnow
from app.errors import NotFoundError, ValidationDomainError
from app.reference import (
    DISCHARGE_PORTS,
    LOADING_PORTS,
    VESSEL_SPECS,
    berth_port_name,
    resolve_port_key,
)
from app.repository import ObservationRepository
from app.schemas import CsvRowError, CsvUploadRequest, CsvUploadResponse, DataStatusResponse
from app.services.chartering import PORT_TO_CODE
from data import cache
from data.ports import schema as berth_schema

MAX_METRICS = 40
MAX_POINTS_PER_METRIC = 2_000


def get_ports_overview(repo: ObservationRepository) -> dict[str, Any]:
    """Return every discharge port with berth details, provenance, and live congestion."""
    ports: list[dict[str, Any]] = []
    for port in DISCHARGE_PORTS:
        name = berth_port_name(port.id)
        berths = berth_schema.berths_for_port(name)
        nodes = berth_schema.nodes_for_port(name)
        entry = port.to_dict()
        entry["berth_port_name"] = name
        entry["is_anchorage"] = not berths and bool(nodes or port.lighterage_required)
        entry["berths"] = [b.to_dict() for b in berths]
        entry["lighterage_nodes"] = [n.to_dict() for n in nodes]
        entry["deepest_berth_m"] = max((b.draft_max_m for b in berths), default=None)
        entry["deepest_on_tide_m"] = max((b.draft_max_on_tide_m for b in berths), default=None)
        entry["live"] = repo.port_live_congestion(name)
        ports.append(entry)

    return {
        "as_of": utcnow(),
        "sources_stale": repo.stale_sources(),
        "provenance": berth_schema.provenance_summary(),
        "commodities": list(berth_schema.COMMODITIES),
        "discharge_ports": ports,
        "loading_ports": [p.to_dict() for p in LOADING_PORTS],
        "vessel_specs": {k: v.to_dict() for k, v in VESSEL_SPECS.items()},
    }


def get_port_berths(port_key: str) -> dict[str, Any]:
    """Return berths and lighterage nodes for one discharge port."""
    _pid, name = resolve_port_key(port_key)
    berths = berth_schema.berths_for_port(name)
    nodes = berth_schema.nodes_for_port(name)
    if not berths and not nodes:
        raise NotFoundError(f"no berth or anchorage data for {port_key!r}")
    return {
        "port": name,
        "berths": [b.to_dict() for b in berths],
        "lighterage_nodes": [n.to_dict() for n in nodes],
        "provenance": berth_schema.provenance_summary(),
    }


def get_ports_catalog() -> list[dict[str, Any]]:
    """Flat port list shaped for the legacy evaluator page."""
    out: list[dict[str, Any]] = []

    for port in DISCHARGE_PORTS:
        berths = berth_schema.berths_for_port(berth_port_name(port.id))
        deepest = max((b.draft_max_m for b in berths), default=port.current_draft_m)
        out.append(
            {
                "code": PORT_TO_CODE.get(port.id, port.id.upper()),
                "port_id": port.id,
                "name": port.name,
                "country": "India",
                "is_indian_hub": True,
                "max_draft": round(deepest, 2),
                "max_loa": port.max_loa_m,
                "max_beam": round(port.max_loa_m / 6.5, 1),
                "discharge_rate": float(port.cargo_rate_tpd),
                "load_rate": 0.0,
                "is_anchorage": port.lighterage_required or not berths,
                "latitude": port.lat,
                "longitude": port.lng,
            }
        )

    for load in LOADING_PORTS:
        terms = costing.LOAD_PORT_TERMS.get(load.id, costing.DEFAULT_LOAD_TERMS)
        out.append(
            {
                "code": PORT_TO_CODE.get(load.id, load.id.upper().replace("-", "_")),
                "port_id": load.id,
                "name": load.name,
                "country": load.country,
                "is_indian_hub": False,
                "max_draft": 18.5,
                "max_loa": 330.0,
                "max_beam": 55.0,
                "discharge_rate": 0.0,
                "load_rate": float(terms[2]),
                "is_anchorage": False,
                "latitude": load.lat,
                "longitude": load.lng,
            }
        )

    return out


def get_time_series(
    repo: ObservationRepository,
    *,
    metrics: str | None,
    prefix: str | None,
    days: int,
    latest_only: bool,
) -> dict[str, Any]:
    """Query cached observations by metric list or namespace prefix."""
    known = repo.known_metrics()

    if metrics:
        wanted = [m.strip() for m in metrics.split(",") if m.strip()]
        missing = [m for m in wanted if m not in known]
    elif prefix:
        wanted = [m for m in known if m.startswith(prefix)]
        missing = []
    else:
        raise ValidationDomainError("pass either metrics= or prefix=")

    if not wanted:
        raise NotFoundError(f"no metrics matched {metrics or prefix!r}")
    if len(wanted) > MAX_METRICS:
        raise ValidationDomainError(f"{len(wanted)} metrics requested; cap is {MAX_METRICS}")

    since = (date.today() - timedelta(days=days)).isoformat()
    rows = repo.read_observations(metrics=wanted, since=since)

    grouped: dict[str, dict[str, Any]] = {}
    for row in rows:
        entry = grouped.setdefault(row["metric"], {"source": row["source"], "points": []})
        entry["points"].append({"date": row["timestamp"], "value": row["value"]})
        entry["source"] = row["source"]

    proxy_adapters = repo.proxy_adapters()
    for metric, entry in grouped.items():
        points = entry["points"]
        if latest_only:
            entry["points"] = points[-1:]
        elif len(points) > MAX_POINTS_PER_METRIC:
            step = len(points) // MAX_POINTS_PER_METRIC + 1
            entry["points"] = points[::step] + points[-1:]
        adapter = cache.adapter_for_metric(metric)
        entry["adapter"] = adapter
        entry["is_proxy"] = adapter in proxy_adapters

    return {
        "as_of": utcnow(),
        "sources_stale": repo.stale_sources(),
        "requested": wanted,
        "missing": missing,
        "series": grouped,
    }


def list_available_metrics(repo: ObservationRepository) -> dict[str, Any]:
    """Group all cached metric names by adapter namespace."""
    metrics = repo.known_metrics()
    namespaces: dict[str, list[str]] = {}
    for metric in metrics:
        namespaces.setdefault(cache.adapter_for_metric(metric), []).append(metric)
    return {"as_of": utcnow(), "count": len(metrics), "namespaces": namespaces}


def get_data_status(state: AppState) -> DataStatusResponse:
    """Report freshness, proxy status, and startup validation notes per adapter."""
    from data.adapters import adapter_metadata

    repo = state.repository()
    sources = repo.read_status()

    seen = {s["source"] for s in sources}
    for name, info in adapter_metadata().items():
        if name not in seen:
            sources.append(
                {
                    "source": name,
                    "last_fetched": None,
                    "last_success": None,
                    "is_stale": True,
                    "age_minutes": None,
                    "row_count": 0,
                    "error": "never fetched",
                    "is_proxy": info["is_proxy"],
                    "source_label": info["source_label"],
                    "notes": [],
                }
            )

    for row in sources:
        problems = state.source_report.get(row["source"]) or []
        if problems:
            row["notes"] = list(row.get("notes") or []) + problems

    sources.sort(key=lambda s: s["source"])

    return DataStatusResponse(
        as_of=utcnow(),
        offline_mode=config.OFFLINE_MODE,
        stale_after_minutes=config.STALE_AFTER_MINUTES,
        snapshot_provenance=state.snapshot_provenance,
        sources=sources,
    )


def trigger_refresh(state: AppState) -> dict[str, Any]:
    """Run all ingestion adapters immediately and return per-source outcomes."""
    from data import ingest

    repo = state.repository()
    outcomes = ingest.refresh_all(repo.conn)
    return {
        "as_of": utcnow(),
        "results": [
            {"source": o.adapter, "rows": o.rows, "is_stale": o.is_stale, "error": o.error} for o in outcomes
        ],
    }


_METRIC_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[A-Za-z0-9_-]+)+$")
_SLUG_RE = re.compile(r"^[a-z0-9_-]{2,40}$")
_MAX_UPLOAD_ROWS = 5_000
_MAX_REPORTED_ERRORS = 50


def _sanitize_upload_filename(raw_name: str) -> str:
    base = Path(raw_name).name.strip()
    if not base or base in {".", ".."} or "/" in raw_name or "\\" in raw_name:
        raise ValidationDomainError("filename must be a plain file name without path separators")
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned or "upload.csv"


def ingest_uploaded_csv(state: AppState, req: CsvUploadRequest) -> CsvUploadResponse:
    """Validate and optionally persist user-uploaded market or bunker CSV rows."""
    safe_name = _sanitize_upload_filename(req.filename)
    reader = csv.DictReader(io.StringIO(req.csv_text.lstrip("\ufeff")))
    raw_fields = [f.strip().lower() for f in (reader.fieldnames or []) if f and f.strip()]

    if not raw_fields:
        raise ValidationDomainError("CSV has no header row")

    field_set = set(raw_fields)
    if {"date", "metric", "value"}.issubset(field_set):
        schema_detected = "metric_series"
    elif {"date", "port", "grade", "price_usd_per_t"}.issubset(field_set):
        schema_detected = "bunker_vlsfo"
    else:
        raise ValidationDomainError(
            "unrecognized CSV columns; expected (date,metric,value) or (date,port,grade,price_usd_per_t)"
        )

    observations: list[cache.Observation] = []
    errors: list[CsvRowError] = []
    metrics_affected: set[str] = set()
    invalid_rows = 0
    total_rows = 0
    source_tag = f"upload:{safe_name}"

    for line_no, raw_row in enumerate(reader, start=2):
        total_rows += 1
        if total_rows > _MAX_UPLOAD_ROWS:
            raise ValidationDomainError(f"CSV exceeds maximum of {_MAX_UPLOAD_ROWS} data rows")

        row = {k.strip().lower(): (v.strip() if v is not None else "") for k, v in raw_row.items() if k}
        raw_date = row.get("date", "")
        try:
            parsed_date = date.fromisoformat(raw_date).isoformat()
        except ValueError:
            invalid_rows += 1
            if len(errors) < _MAX_REPORTED_ERRORS:
                errors.append(CsvRowError(row=line_no, message=f"invalid ISO date {raw_date!r}"))
            continue

        if schema_detected == "metric_series":
            metric = row.get("metric", "")
            raw_val = row.get("value", "")
            if not _METRIC_RE.match(metric):
                invalid_rows += 1
                if len(errors) < _MAX_REPORTED_ERRORS:
                    errors.append(CsvRowError(row=line_no, message=f"invalid metric name {metric!r}"))
                continue
            try:
                value = float(raw_val)
            except ValueError:
                value = float("nan")
            if not math.isfinite(value) or value <= 0 or value >= 1_000_000:
                invalid_rows += 1
                if len(errors) < _MAX_REPORTED_ERRORS:
                    errors.append(
                        CsvRowError(row=line_no, message=f"value must be finite in (0, 1000000): {raw_val!r}")
                    )
                continue
        else:
            port = row.get("port", "").lower()
            grade = row.get("grade", "").lower()
            raw_val = row.get("price_usd_per_t", "")
            if not _SLUG_RE.match(port) or not _SLUG_RE.match(grade):
                invalid_rows += 1
                if len(errors) < _MAX_REPORTED_ERRORS:
                    errors.append(CsvRowError(row=line_no, message="invalid port or bunker grade identifier"))
                continue
            metric = f"bunker.{grade}.{port}"
            try:
                value = float(raw_val)
            except ValueError:
                value = float("nan")
            if not math.isfinite(value) or value <= 0 or value >= 10_000:
                invalid_rows += 1
                if len(errors) < _MAX_REPORTED_ERRORS:
                    errors.append(
                        CsvRowError(row=line_no, message=f"bunker price must be in (0, 10000): {raw_val!r}")
                    )
                continue

        observations.append((metric, parsed_date, value, source_tag))
        metrics_affected.add(metric)

    written = 0
    derived_updated = 0
    if not req.dry_run and observations:
        from data import ingest

        repo = state.repository()
        written = cache.write_observations(repo.conn, observations)
        cache.write_status(
            repo.conn,
            "upload",
            is_stale=False,
            row_count=written,
            succeeded=True,
            is_proxy=False,
            source_label=f"Validated CSV upload ({safe_name})",
            notes=[f"Imported {written} observations across {len(metrics_affected)} metric(s)"],
        )
        if any(m.startswith(("baltic.", "equity.")) for m in metrics_affected):
            derived_updated = ingest.derive_freight_rates(repo.conn)

    return CsvUploadResponse(
        filename=safe_name,
        schema_detected=schema_detected,
        dry_run=req.dry_run,
        valid_rows=len(observations),
        invalid_rows=invalid_rows,
        written=written,
        metrics_affected=sorted(metrics_affected),
        derived_rates_updated=derived_updated,
        errors=errors,
        as_of=utcnow(),
    )
