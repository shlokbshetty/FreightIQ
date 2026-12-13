"""Baseline API characterization tests guarding current HTTP contracts."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import app


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(config, "CACHE_DB", tmp_path / "api_test_cache.db")
    monkeypatch.setattr(config, "OFFLINE_MODE", True)
    monkeypatch.setattr(config, "SCHEDULER_ENABLED", False)
    monkeypatch.setattr(config, "REFRESH_ON_STARTUP", False)
    with TestClient(app) as test_client:
        yield test_client


def test_health(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["offline_mode"] is True


def test_ports_and_berths(client: TestClient):
    res = client.get("/api/ports")
    assert res.status_code == 200
    body = res.json()
    assert len(body["discharge_ports"]) == 7
    assert len(body["loading_ports"]) > 0
    assert set(body["vessel_specs"]) == {"Handysize", "Supramax", "Panamax", "Capesize"}
    assert "provenance" in body
    assert "sources_stale" in body

    for key in ("vizag", "Visakhapatnam"):
        berths = client.get(f"/api/ports/{key}/berths")
        assert berths.status_code == 200
        assert len(berths.json()["berths"]) > 0

    missing = client.get("/api/ports/unknown-port/berths")
    assert missing.status_code == 404


def test_ports_catalog(client: TestClient):
    res = client.get("/api/ports/catalog")
    assert res.status_code == 200
    items = res.json()
    codes = {item["code"] for item in items}
    assert {"PPA", "VIZAG", "HALDIA", "NEWCASTLE"}.issubset(codes)


def test_match(client: TestClient):
    for port in ("paradip", "haldia"):
        res = client.post(
            "/api/match",
            json={"discharge_port_id": port, "cargo_tonnes": 55_000, "commodity": "thermal_coal"},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["discharge_port_id"] == port
        assert len(body["recommendations"]) == 4
        assert "provenance" in body

    assert (
        client.post("/api/match", json={"discharge_port_id": "rotterdam", "cargo_tonnes": 50_000}).status_code
        == 404
    )
    assert (
        client.post("/api/match", json={"discharge_port_id": "paradip", "cargo_tonnes": 0}).status_code == 422
    )


def test_forecast(client: TestClient):
    res = client.post(
        "/api/forecast",
        json={
            "vessel_class": "Supramax",
            "horizon_days": 90,
            "history_days": 90,
            "scenario": {"bunker": 750},
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["vessel_class"] == "Supramax"
    assert len(body["history"]) == 90
    assert len(body["forecast"]) == 90
    assert len(body["intervals"]["p80"]) == 90
    assert len(body["intervals"]["p95"]) == 90
    assert "accuracy" in body
    assert body["model"] in {"sarimax", "naive-fallback"}

    bad = client.post("/api/forecast", json={"vessel_class": "Supramax", "horizon_days": 45})
    assert bad.status_code == 422


def test_contract_and_multiport(client: TestClient):
    res = client.post(
        "/api/contract",
        json={
            "load_port_id": "newcastle",
            "discharge_port_id": "paradip",
            "vessel_class": "Supramax",
            "cargo_tonnes": 55_000,
            "num_voyages": 4,
            "cvc_discount_pct": 5.0,
        },
    )
    assert res.status_code == 200
    body = res.json()
    for field in (
        "spot_total_cr",
        "cvc_total_cr",
        "delta_cr",
        "break_even_usd_per_t",
        "ptc",
        "cheapest_structure",
    ):
        assert field in body
    assert len(body["line_items"]) == 5
    assert len(body["voyages"]) == 4

    assert client.post("/api/contract", json={"num_voyages": 0}).status_code == 422

    mp = client.post(
        "/api/contract/multiport",
        json={
            "load_port_id": "newcastle",
            "discharge_port_ids": ["gangavaram", "haldia"],
            "vessel_class": "Panamax",
            "total_tonnes": 72_000,
        },
    )
    assert mp.status_code == 200
    mp_body = mp.json()
    assert {"baseline", "options", "verdict"}.issubset(mp_body)

    bad_mp = client.post(
        "/api/contract/multiport",
        json={"discharge_port_ids": ["gangavaram", "unknown-port"]},
    )
    assert bad_mp.status_code == 400


def test_evaluate(client: TestClient):
    res = client.post(
        "/api/evaluate",
        json={
            "cargo_tonnage": 55_000,
            "origin_code": "NEWCASTLE",
            "destination_code": "PPA",
            "vessel_code": "SUPRAMAX",
            "num_voyages": 4,
            "cvc_discount_pct": 5.0,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert len(body["voyages"]) == 4
    assert len(body["p10_rates"]) == 4
    assert len(body["p50_rates"]) == 4
    assert len(body["p90_rates"]) == 4
    assert "lighterage_plan" in body

    bad_vessel = client.post(
        "/api/evaluate",
        json={
            "cargo_tonnage": 55_000,
            "origin_code": "NEWCASTLE",
            "destination_code": "PPA",
            "vessel_code": "VLCC",
        },
    )
    assert bad_vessel.status_code == 400


def test_series_and_data_status(client: TestClient):
    s1 = client.get("/api/series", params={"metrics": "baltic.bdi", "days": 365})
    assert s1.status_code == 200
    assert "baltic.bdi" in s1.json()["series"]

    s2 = client.get("/api/series", params={"prefix": "congestion", "days": 365, "latest_only": "true"})
    assert s2.status_code == 200
    assert all(len(v["points"]) <= 1 for v in s2.json()["series"].values())

    assert client.get("/api/series").status_code == 400
    assert client.get("/api/series", params={"prefix": "does_not_exist"}).status_code == 404

    metrics = client.get("/api/series/metrics")
    assert metrics.status_code == 200
    assert metrics.json()["count"] > 0
    assert "namespaces" in metrics.json()

    status = client.get("/api/data/status")
    assert status.status_code == 200
    assert status.json()["offline_mode"] is True
    assert len(status.json()["sources"]) > 0

    refresh = client.post("/api/data/refresh")
    assert refresh.status_code == 200
    assert len(refresh.json()["results"]) > 0
