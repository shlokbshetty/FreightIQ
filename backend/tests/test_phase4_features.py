"""Tests for Phase 4 features: what-if scenarios, accuracy tracking, CSV upload, and alerts."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import app
from data import cache


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(config, "CACHE_DB", tmp_path / "phase4_cache.db")
    monkeypatch.setattr(config, "OFFLINE_MODE", True)
    monkeypatch.setattr(config, "SCHEDULER_ENABLED", False)
    monkeypatch.setattr(config, "REFRESH_ON_STARTUP", False)
    with TestClient(app) as test_client:
        yield test_client


def test_forecast_returns_driver_baselines_and_what_if_scenario(client: TestClient):
    base_res = client.post(
        "/api/forecast",
        json={"vessel_class": "Supramax", "horizon_days": 90, "history_days": 90},
    )
    assert base_res.status_code == 200
    base_body = base_res.json()
    baselines = base_body["driver_baselines"]
    assert "bunker" in baselines and baselines["bunker"] > 0
    assert "monsoon" in baselines

    scen_res = client.post(
        "/api/forecast",
        json={
            "vessel_class": "Supramax",
            "horizon_days": 90,
            "history_days": 90,
            "scenario": {"bunker": baselines["bunker"] * 1.4, "monsoon": 1.0},
        },
    )
    assert scen_res.status_code == 200
    scen_body = scen_res.json()
    assert any("What-if applied" in note for note in scen_body["notes"])
    assert len(scen_body["forecast"]) == 90


def test_forecast_accuracy_tracking_and_snapshot_join(client: TestClient):
    fc = client.post(
        "/api/forecast",
        json={"vessel_class": "Supramax", "horizon_days": 30, "history_days": 60},
    )
    assert fc.status_code == 200
    target_date = fc.json()["forecast"][29]["date"]

    # Insert an observed actual matching the 30-day target date to verify snapshot join.
    state = app.state.freightiq
    cache.write_observations(
        state.conn,
        [("freight.rate.supramax", target_date, 21.5, "test:actual")],
    )

    acc = client.get("/api/forecast/accuracy", params={"vessel_class": "Supramax", "horizon_days": 30})
    assert acc.status_code == 200
    body = acc.json()
    assert body["metrics"]["sample_count"] >= 1
    assert body["metrics"]["mae"] is not None
    assert body["metrics"]["rmse"] is not None
    assert body["metrics"]["mape"] is not None
    assert body["metrics"]["baseline_mape"] is not None
    assert 0.0 <= body["metrics"]["coverage_80_pct"] <= 100.0
    assert body["tracked_snapshots_count"] >= 1


def test_csv_upload_dry_run_persist_and_validation(client: TestClient):
    bad_name = client.post(
        "/api/data/upload",
        json={
            "filename": "../evil.csv",
            "csv_text": "date,metric,value\n2026-09-11,bunker.vlsfo.singapore,610\n",
        },
    )
    assert bad_name.status_code == 400

    bunker_csv = "\n".join(
        [
            "date,port,grade,price_usd_per_t",
            "2026-09-11,singapore,vlsfo,615.5",
            "bad-date,singapore,vlsfo,620.0",
            "2026-09-12,singapore,vlsfo,-10",
        ]
    )
    dry = client.post(
        "/api/data/upload",
        json={"filename": "quotes.csv", "csv_text": bunker_csv, "dry_run": True},
    )
    assert dry.status_code == 200
    dry_body = dry.json()
    assert dry_body["schema_detected"] == "bunker_vlsfo"
    assert dry_body["valid_rows"] == 1
    assert dry_body["invalid_rows"] == 2
    assert dry_body["written"] == 0
    assert len(dry_body["errors"]) == 2

    commit = client.post(
        "/api/data/upload",
        json={"filename": "quotes.csv", "csv_text": bunker_csv, "dry_run": False},
    )
    assert commit.status_code == 200
    commit_body = commit.json()
    assert commit_body["written"] == 1
    assert "bunker.vlsfo.singapore" in commit_body["metrics_affected"]

    metric_csv = "date,metric,value\n2026-09-11,baltic.bdi,1920.0\n"
    derived = client.post(
        "/api/data/upload",
        json={"filename": "bdi.csv", "csv_text": metric_csv, "dry_run": False},
    )
    assert derived.status_code == 200
    assert derived.json()["schema_detected"] == "metric_series"
    assert derived.json()["derived_rates_updated"] > 0


def test_alerts_endpoint_detects_cost_spike_and_congestion(client: TestClient):
    state = app.state.freightiq
    latest_bunker = cache.latest_observation(state.conn, "bunker.vlsfo.singapore")
    assert latest_bunker is not None
    next_day = (date.fromisoformat(str(latest_bunker["timestamp"])) + timedelta(days=1)).isoformat()
    cache.write_observations(
        state.conn,
        [("bunker.vlsfo.singapore", next_day, float(latest_bunker["value"]) * 1.45, "test:spike")],
    )

    res = client.get("/api/alerts", params={"z_threshold": 1.8, "pct_threshold": 8.0})
    assert res.status_code == 200
    body = res.json()
    assert body["total"] > 0
    bunker_alerts = [a for a in body["alerts"] if a["metric"] == "bunker.vlsfo.singapore"]
    assert len(bunker_alerts) == 1
    assert bunker_alerts[0]["category"] == "cost"
    assert bunker_alerts[0]["severity"] == "high"
    assert bunker_alerts[0]["z_score"] > 1.8
