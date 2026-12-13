"""Statistical spike and operational disruption alerts computed from cached series."""

from __future__ import annotations

import math
from typing import Literal

from app.deps import utcnow
from app.repository import ObservationRepository
from app.schemas import AlertItem, AlertsResponse
from data import cache

_WATCHED_SERIES: list[tuple[str, Literal["market", "cost"], str]] = [
    ("freight.rate.capesize", "market", "Capesize spot route rate"),
    ("freight.rate.panamax", "market", "Panamax spot route rate"),
    ("freight.rate.supramax", "market", "Supramax spot route rate"),
    ("freight.rate.handysize", "market", "Handysize spot route rate"),
    ("baltic.bdi", "market", "Baltic Dry Index proxy"),
    ("bunker.vlsfo.singapore", "cost", "Singapore VLSFO bunker"),
    ("commodity.coal.api2", "cost", "Thermal coal (API2)"),
    ("commodity.coal.au_daily", "cost", "Australian thermal coal"),
    ("commodity.iron_ore.62fe", "market", "Iron ore 62% Fe"),
    ("macro.usdinr", "cost", "USD/INR exchange rate"),
]

_SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}
_CONGESTION_HIGH_DAYS = 5.0
_CONGESTION_MEDIUM_DAYS = 3.0


def _rolling_stats(values: list[float]) -> tuple[float | None, float | None]:
    if len(values) < 15:
        return None, None
    window = values[-61:-1] if len(values) > 61 else values[:-1]
    if len(window) < 10:
        return None, None
    mean = sum(window) / len(window)
    variance = sum((v - mean) ** 2 for v in window) / len(window)
    std = math.sqrt(variance)
    z_score = (values[-1] - mean) / std if std > 1e-9 else 0.0
    prev = values[max(0, len(values) - 6)]
    pct_5d = ((values[-1] - prev) / prev * 100.0) if abs(prev) > 1e-9 else 0.0
    return z_score, pct_5d


def compute_alerts(
    repo: ObservationRepository,
    *,
    z_threshold: float = 2.0,
    pct_threshold: float = 8.0,
) -> AlertsResponse:
    """Detect statistical spikes, congestion queues, and monsoon/weather stoppages."""
    proxy_adapters = repo.proxy_adapters()
    alerts: list[AlertItem] = []

    # ── Market and cost spikes ────────────────────────────────────────────────
    watched_metrics = [m for m, _, _ in _WATCHED_SERIES]
    rows = repo.read_observations(metrics=watched_metrics)
    by_metric: dict[str, list[tuple[str, float, str]]] = {}
    for row in rows:
        by_metric.setdefault(row["metric"], []).append(
            (str(row["timestamp"]), float(row["value"]), str(row["source"]))
        )

    for metric, category, label in _WATCHED_SERIES:
        pts = by_metric.get(metric) or []
        values = [v for _, v, _ in pts]
        z_score, pct_5d = _rolling_stats(values)
        if z_score is None or pct_5d is None:
            continue

        triggered_z = abs(z_score) >= z_threshold
        triggered_pct = abs(pct_5d) >= pct_threshold
        if not (triggered_z or triggered_pct):
            continue

        latest_ts, latest_val, source = pts[-1]
        direction = "spike" if (z_score >= 0 and pct_5d >= 0) or z_score > 0 else "drop"
        severity: Literal["high", "medium", "low"] = (
            "high" if abs(z_score) >= z_threshold + 0.8 or abs(pct_5d) >= pct_threshold * 1.8 else "medium"
        )
        adapter = cache.adapter_for_metric(metric)
        alerts.append(
            AlertItem(
                id=f"spike-{metric}",
                category=category,
                severity=severity,
                title=f"{label} {direction}: {pct_5d:+.1f}% (z={z_score:+.2f})",
                detail=(
                    f"Latest print {latest_val:.2f} on {latest_ts}; {pct_5d:+.1f}% over 5 observations "
                    f"and {z_score:+.2f} standard deviations vs trailing 60-point mean."
                ),
                metric=metric,
                current_value=round(latest_val, 3),
                z_score=round(z_score, 2),
                pct_change_5d=round(pct_5d, 2),
                observed_at=latest_ts,
                source=source,
                is_proxy=adapter in proxy_adapters,
            )
        )

    # ── Port congestion & weather disruptions ─────────────────────────────────
    known = repo.known_metrics()
    congestion_metrics = [
        m
        for m in known
        if m.startswith("congestion.") and (m.endswith(".wait_days") or m.endswith(".vessels_at_anchor"))
    ]
    weather_metrics = [
        m
        for m in known
        if m.startswith("weather.") and (m.endswith(".work_stopped") or m.endswith(".wind_kmh"))
    ]

    extra_rows = (
        repo.read_observations(metrics=congestion_metrics + weather_metrics)
        if (congestion_metrics or weather_metrics)
        else []
    )
    extra_by_metric: dict[str, list[tuple[str, float, str]]] = {}
    for row in extra_rows:
        extra_by_metric.setdefault(row["metric"], []).append(
            (str(row["timestamp"]), float(row["value"]), str(row["source"]))
        )

    for metric in congestion_metrics:
        if not metric.endswith(".wait_days"):
            continue
        pts = extra_by_metric.get(metric) or []
        if not pts:
            continue
        ts, wait_days, source = pts[-1]
        if wait_days < _CONGESTION_MEDIUM_DAYS:
            continue
        port = metric.split(".")[1]
        anchored_pts = extra_by_metric.get(f"congestion.{port}.vessels_at_anchor") or []
        anchored = int(anchored_pts[-1][1]) if anchored_pts else None
        severity = "high" if wait_days >= _CONGESTION_HIGH_DAYS else "medium"
        alerts.append(
            AlertItem(
                id=f"congestion-{port}",
                category="congestion",
                severity=severity,
                title=f"Berth queue at {port}: {wait_days:.1f}d wait",
                detail=(
                    f"Average anchorage wait {wait_days:.1f} days"
                    + (f", {anchored} vessels at anchor." if anchored is not None else ".")
                    + " Price expected demurrage into fixtures."
                ),
                metric=metric,
                current_value=round(wait_days, 2),
                observed_at=ts,
                source=source,
                is_proxy="congestion" in proxy_adapters,
            )
        )

    for metric in weather_metrics:
        if not metric.endswith(".work_stopped"):
            continue
        pts = extra_by_metric.get(metric) or []
        if not pts:
            continue
        recent = pts[-14:]
        stopped_days = sum(1 for _, v, _ in recent if v >= 1.0)
        if stopped_days < 2:
            continue
        port = metric.split(".")[1]
        wind_pts = extra_by_metric.get(f"weather.{port}.wind_kmh") or []
        wind = wind_pts[-1][1] if wind_pts else None
        severity = "high" if stopped_days >= 5 else "medium"
        alerts.append(
            AlertItem(
                id=f"weather-{port}",
                category="weather",
                severity=severity,
                title=f"Weather disruption at {port}: {stopped_days} stop days",
                detail=(
                    f"{stopped_days} of the trailing/forecast 14 days exceed the rainfall stoppage threshold"
                    + (f", peak wind {wind:.0f} km/h." if wind is not None else ".")
                ),
                metric=metric,
                current_value=float(stopped_days),
                observed_at=recent[-1][0],
                source=recent[-1][2],
                is_proxy="weather" in proxy_adapters,
            )
        )

    alerts.sort(
        key=lambda a: (
            _SEVERITY_ORDER[a.severity],
            -(abs(a.z_score) if a.z_score is not None else a.current_value),
        )
    )
    high_count = sum(1 for a in alerts if a.severity == "high")

    return AlertsResponse(
        as_of=utcnow(),
        z_threshold=z_threshold,
        pct_threshold=pct_threshold,
        total=len(alerts),
        high_count=high_count,
        alerts=alerts,
        sources_stale=repo.stale_sources(),
    )
