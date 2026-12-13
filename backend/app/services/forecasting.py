"""Forecasting orchestration over cached observations and trained SARIMAX bundles."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np

from app.deps import AppState, utcnow
from app.errors import ServiceUnavailableError
from app.schemas import (
    AccuracyTrackingResponse,
    ForecastAccuracyMetrics,
    ForecastRequest,
    ForecastResponse,
    ForecastVsActualPoint,
    VesselClassName,
)
from data.adapters.base import format_safe_error
from models import project

log = logging.getLogger(__name__)

#: What-if keys accepted from the client, mapped onto model features. Client
#: sends natural units; the model operates in logs for price and FX series.
SCENARIO_KEYS: dict[str, tuple[str, bool]] = {
    "bdi": ("log_bdi", True),
    "bunker": ("log_bunker", True),
    "coal": ("log_coal", True),
    "iron_ore": ("log_iron_ore", True),
    "usdinr": ("log_usdinr", True),
    "monsoon": ("monsoon", False),
}


def translate_scenario(scenario: dict[str, float] | None) -> dict[str, float]:
    """Convert client natural-unit scenario overrides into model feature space."""
    out: dict[str, float] = {}
    for key, value in (scenario or {}).items():
        mapped = SCENARIO_KEYS.get(key)
        if not mapped:
            continue
        feature, take_log = mapped
        out[feature] = float(np.log(max(float(value), 1e-6))) if take_log else float(value)
    return out


def _extract_driver_baselines(frame: Any) -> dict[str, float]:
    """Return latest observed values for scenario drivers in natural units."""
    missing_feats = set(frame.attrs.get("missing_features") or [])
    baselines: dict[str, float] = {}
    for key, (col, is_log) in SCENARIO_KEYS.items():
        if col in frame.columns and col not in missing_feats:
            raw = float(frame[col].iloc[-1])
            baselines[key] = round(float(np.exp(raw)) if is_log else raw, 2)
    return baselines


def generate_forecast(state: AppState, req: ForecastRequest) -> ForecastResponse:
    """Build history, forward projection, confidence bands, and driver attribution."""
    repo = state.repository()
    vessel_class = req.vessel_class.lower()
    notes: list[str] = []

    try:
        frame = project.build_feature_frame(repo.conn, vessel_class)
    except ValueError as exc:
        raise ServiceUnavailableError(f"no cached observations for {req.vessel_class}: {exc}") from exc

    history_tail = frame.iloc[-req.history_days :]
    history = [
        {"date": ts.date().isoformat(), "value": round(float(v), 3)}
        for ts, v in zip(history_tail.index, history_tail["rate"], strict=True)
    ]

    bundle = state.model_for(vessel_class)
    drivers: list[dict[str, Any]] = []
    model_label = "sarimax"

    if bundle is None:
        notes.append("No trained model for this class. Run train.py; serving a random-walk fallback.")
        model_label = "naive-fallback"
        result = project.naive_projection(frame, max(project.HORIZONS))
    else:
        try:
            result = project.forecast(
                bundle,
                frame,
                horizons=project.HORIZONS,
                scenario=translate_scenario(req.scenario),
            )
            level = float(result["_point"][min(req.horizon_days, len(result["_point"])) - 1])
            drivers = project.driver_contributions(
                bundle,
                frame,
                result["_exog"],
                level_usd=level,
                horizon=req.horizon_days,
            )
        except Exception as exc:  # noqa: BLE001 - a bad model must not take out the screen
            log.warning(
                "projection failed for %s (%s); falling back",
                vessel_class,
                format_safe_error(exc),
            )
            notes.append(f"Projection failed ({type(exc).__name__}); serving a random-walk fallback.")
            model_label = "naive-fallback"
            result = project.naive_projection(frame, max(project.HORIZONS))

    if not req.scenario:
        origin_date = frame.index[-1].date().isoformat()
        full_fc = result["forecast"]
        p80 = result["intervals"]["p80"]
        snapshots = []
        for h in project.HORIZONS:
            if h <= len(full_fc):
                snapshots.append(
                    (
                        vessel_class,
                        origin_date,
                        full_fc[h - 1]["date"],
                        h,
                        float(full_fc[h - 1]["value"]),
                        float(p80[h - 1]["lower"]),
                        float(p80[h - 1]["upper"]),
                        model_label,
                    )
                )
        if snapshots:
            repo.save_forecast_snapshots(snapshots)

    horizon = req.horizon_days
    forecast = result["forecast"][:horizon]
    intervals = {name: points[:horizon] for name, points in result["intervals"].items()}

    class_metrics = (state.metrics.get("classes") or {}).get(vessel_class) or {}
    horizon_scores = (class_metrics.get("horizons") or {}).get(str(horizon)) or {}
    accuracy = {
        "mape": horizon_scores.get("mape"),
        "rmse": horizon_scores.get("rmse"),
        "folds": horizon_scores.get("folds"),
        "horizon_days": horizon,
        "backtest": state.metrics.get("backtest"),
    }
    if accuracy["mape"] is None:
        notes.append("No backtest scores yet. Run train.py to populate models/metrics.json.")

    if req.scenario:
        notes.append(f"What-if applied: {req.scenario}")

    if frame.attrs.get("missing_features"):
        notes.append("regressors unavailable and neutralised: " + ", ".join(frame.attrs["missing_features"]))

    own = project.OWN_DRIVER.get(vessel_class)
    if own and bundle is not None:
        notes.append(f"{own} excluded from this class's regressors: it derives the target")

    return ForecastResponse(
        vessel_class=req.vessel_class,
        history=history,
        forecast=forecast,
        intervals=intervals,
        drivers=drivers,
        accuracy=accuracy,
        as_of=utcnow(),
        sources_stale=repo.stale_sources(),
        model=model_label,
        notes=notes,
        driver_baselines=_extract_driver_baselines(frame),
    )


def get_forecast_accuracy(
    state: AppState,
    vessel_class: VesselClassName,
    horizon_days: int = 30,
) -> AccuracyTrackingResponse:
    """Compute rolling-origin forecast-vs-actual performance and return matured snapshots."""
    repo = state.repository()
    vc_lower = vessel_class.lower()

    try:
        frame = project.build_feature_frame(repo.conn, vc_lower)
        evaluation = project.evaluate_forecast_vs_actual(
            frame,
            state.model_for(vc_lower),
            vc_lower,
            horizon=horizon_days,
        )
    except ValueError as exc:
        raise ServiceUnavailableError(f"cannot evaluate forecast accuracy for {vessel_class}: {exc}") from exc

    tracked = repo.read_forecast_vs_actual(vc_lower)
    return AccuracyTrackingResponse(
        vessel_class=vessel_class,
        horizon_days=horizon_days,
        model="sarimax" if state.model_for(vc_lower) is not None else "naive-fallback",
        points=[ForecastVsActualPoint(**p) for p in evaluation["points"]],
        metrics=ForecastAccuracyMetrics(**evaluation["metrics"]),
        tracked_snapshots_count=len(tracked),
        tracked_snapshots=tracked,
        as_of=utcnow(),
    )
