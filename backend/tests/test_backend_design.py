"""Tests for Phase 2 backend design: validation, errors, logging, config, and repository."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import config
from app.config import load_settings
from app.logging_config import JsonFormatter, request_id_var
from app.main import app
from app.repository import ObservationRepository
from data.adapters.base import RedactingLogFilter


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(config, "CACHE_DB", tmp_path / "design_cache.db")
    monkeypatch.setattr(config, "OFFLINE_MODE", True)
    monkeypatch.setattr(config, "SCHEDULER_ENABLED", False)
    monkeypatch.setattr(config, "REFRESH_ON_STARTUP", False)
    with TestClient(app) as test_client:
        yield test_client


def test_request_id_header_and_error_envelopes(client: TestClient):
    res = client.get("/api/health", headers={"X-Request-ID": "req-abc-123"})
    assert res.status_code == 200
    assert res.headers["X-Request-ID"] == "req-abc-123"

    auto = client.get("/api/health")
    assert auto.status_code == 200
    assert auto.headers["X-Request-ID"]

    not_found = client.get("/api/ports/unknown-port/berths", headers={"X-Request-ID": "nf-1"})
    assert not_found.status_code == 404
    nf_body = not_found.json()
    assert nf_body["detail"]
    assert nf_body["error"]["code"] == "NOT_FOUND"
    assert nf_body["error"]["request_id"] == "nf-1"

    bad_req = client.post(
        "/api/contract",
        json={"discharge_port_id": "unknown-port"},
        headers={"X-Request-ID": "bad-1"},
    )
    assert bad_req.status_code == 400
    assert bad_req.json()["error"]["code"] == "BAD_REQUEST"
    assert bad_req.json()["error"]["request_id"] == "bad-1"


def test_strict_input_validation_returns_422_envelope(client: TestClient):
    cases = [
        ("/api/forecast", {"scenario": {"unknown_driver": 10.0}}),
        ("/api/forecast", {"scenario": {"bunker": -50.0}}),
        ("/api/forecast", {"scenario": {"monsoon": 2.0}}),
        ("/api/contract", {"demurrage_usd_per_day": -1.0}),
        ("/api/contract/multiport", {"discharge_port_ids": ["paradip", "paradip"]}),
    ]
    for path, payload in cases:
        res = client.post(path, json=payload)
        assert res.status_code == 422, f"{path} with {payload} returned {res.status_code}"
        body = res.json()
        assert body["error"]["code"] == "VALIDATION_ERROR"
        assert isinstance(body["error"].get("details"), list)
        assert body["detail"]


def test_unhandled_exception_returns_safe_500(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(config, "CACHE_DB", tmp_path / "err_cache.db")
    monkeypatch.setattr(config, "OFFLINE_MODE", True)
    monkeypatch.setattr(config, "SCHEDULER_ENABLED", False)
    monkeypatch.setattr(config, "REFRESH_ON_STARTUP", False)

    from app.services import market_data

    def explode(*_args, **_kwargs):
        raise RuntimeError(r"boom at C:\secret\path.py?api_key=TOPSECRET999")

    monkeypatch.setattr(market_data, "get_ports_overview", explode)
    with TestClient(app, raise_server_exceptions=False) as err_client:
        res = err_client.get("/api/ports", headers={"X-Request-ID": "err-500"})

    assert res.status_code == 500
    body = res.json()
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert body["error"]["request_id"] == "err-500"
    assert "TOPSECRET999" not in res.text
    assert r"C:\secret" not in res.text


def test_load_settings_validates_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("FREIGHTIQ_ENV", "production")
    monkeypatch.setenv("FREIGHTIQ_LOG_LEVEL", "debug")
    monkeypatch.setenv("FREIGHTIQ_LOG_FORMAT", "invalid_fmt")
    monkeypatch.setenv("FREIGHTIQ_REFRESH_MINUTES", "0")
    monkeypatch.setenv("FREIGHTIQ_USD_INR", "-5")
    monkeypatch.setenv("FREIGHTIQ_CORS_ORIGINS", "https://a.example, https://b.example")

    loaded = load_settings()
    assert loaded.env == "production"
    assert loaded.log_level == "DEBUG"
    assert loaded.log_format == "json"
    assert loaded.refresh_interval_minutes == 60
    assert loaded.usd_inr == 88.4
    assert loaded.cors_origins == ("https://a.example", "https://b.example")


def test_json_formatter_includes_request_id_and_redacts(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("FRED_API_KEY", "SECRET_JSON_LOG_123")
    flt = RedactingLogFilter()
    formatter = JsonFormatter()

    token = request_id_var.set("req-log-42")
    try:
        record = logging.LogRecord(
            "freightiq.test",
            logging.INFO,
            "test.py",
            10,
            "calling ?api_key=%s",
            ("SECRET_JSON_LOG_123",),
            None,
        )
        record.method = "GET"
        record.status_code = 200
        flt.filter(record)
        parsed = json.loads(formatter.format(record))
    finally:
        request_id_var.reset(token)

    assert parsed["request_id"] == "req-log-42"
    assert parsed["method"] == "GET"
    assert parsed["status_code"] == 200
    assert "SECRET_JSON_LOG_123" not in parsed["message"]
    assert "[REDACTED]" in parsed["message"]


def test_observation_repository_queries(conn):
    repo = ObservationRepository(conn, stale_after_minutes=180)
    assert "baltic.bdi" in repo.known_metrics()
    assert (repo.latest_value("baltic.bdi") or 0.0) > 0
    assert "baltic" in repo.proxy_adapters()
    assert len(repo.stale_sources()) > 0
    congestion = repo.port_live_congestion("Paradip")
    assert congestion["wait_days"] is not None
