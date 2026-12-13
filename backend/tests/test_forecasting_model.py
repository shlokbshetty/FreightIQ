"""Forecasting model tests: data shape, valid ranges, reproducibility, and baseline accuracy."""

from __future__ import annotations

import math

import numpy as np

from models import project


def test_feature_frame_shape_and_finiteness(conn):
    frame = project.build_feature_frame(conn, "supramax")
    assert len(frame) >= 120
    assert "rate" in frame.columns
    assert "log_rate" in frame.columns
    for col in project.FEATURES:
        assert col in frame.columns
        assert np.isfinite(frame[col].to_numpy(dtype=float)).all()
    assert (frame["rate"] > 0).all()

    exog = project.future_exog(frame, steps=90, features=project.exog_features_for("supramax"))
    assert exog.shape == (90, len(project.exog_features_for("supramax")))
    assert np.isfinite(exog.to_numpy(dtype=float)).all()


def test_forecast_valid_ranges_and_ordered_intervals(conn):
    frame = project.build_feature_frame(conn, "handysize")
    bundle = project.fit(frame, "handysize")
    result = project.forecast(bundle, frame, horizons=project.HORIZONS)

    points = result["forecast"]
    p80 = result["intervals"]["p80"]
    p95 = result["intervals"]["p95"]
    assert len(points) == 180
    assert len(p80) == 180
    assert len(p95) == 180

    for pt, b80, b95 in zip(points, p80, p95, strict=True):
        assert pt["value"] > 0
        assert b95["lower"] <= b80["lower"] <= pt["value"] <= b80["upper"] <= b95["upper"]

    first_width = p80[0]["upper"] - p80[0]["lower"]
    last_width = p80[-1]["upper"] - p80[-1]["lower"]
    assert last_width > first_width


def test_model_fit_is_reproducible(conn):
    frame = project.build_feature_frame(conn, "supramax")
    first_bundle = project.fit(frame, "supramax")
    second_bundle = project.fit(frame, "supramax")

    assert math.isclose(first_bundle.aic, second_bundle.aic, rel_tol=1e-5, abs_tol=1e-5)

    first_fc = project.forecast(first_bundle, frame, horizons=(90,))["forecast"]
    second_fc = project.forecast(second_bundle, frame, horizons=(90,))["forecast"]
    for a, b in zip(first_fc, second_fc, strict=True):
        assert math.isclose(a["value"], b["value"], rel_tol=1e-4, abs_tol=1e-4)


def test_rolling_accuracy_against_persistence_baseline(conn):
    for vessel_class in ("handysize", "supramax"):
        frame = project.build_feature_frame(conn, vessel_class)
        bundle = project.fit(frame, vessel_class)
        evaluation = project.evaluate_forecast_vs_actual(frame, bundle, vessel_class, horizon=30, folds=4)
        metrics = evaluation["metrics"]
        assert metrics["sample_count"] >= 2
        assert 0.0 <= metrics["mape"] < 25.0
        assert metrics["mae"] > 0.0
        assert metrics["rmse"] > 0.0
        assert metrics["baseline_mape"] > 0.0
        assert 0.0 <= metrics["coverage_80_pct"] <= 100.0
