"""Tests for the error-redaction guard and log scrubbing in data.adapters.base."""

from __future__ import annotations

import io
import logging
import urllib.error
import urllib.parse
from email.message import Message

import pytest

from app import config
from data.adapters import base
from data.adapters.base import (
    RedactingLogFilter,
    SourceAdapter,
    format_safe_error,
    http_get,
    redact_error,
)


def test_redact_error_scrubs_env_secrets_raw_and_url_encoded(monkeypatch: pytest.MonkeyPatch):
    secret = "TE_key+123/secret=abc"
    encoded = urllib.parse.quote(secret, safe="")
    monkeypatch.setenv("TRADINGECONOMICS_KEY", secret)
    monkeypatch.setenv("FRED_API_KEY", "FRED_SECRET_999")

    raw_msg = f"failed fetching ?c={encoded} and literal {secret} with FRED_SECRET_999"
    redacted = redact_error(raw_msg)

    assert secret not in redacted
    assert encoded not in redacted
    assert "FRED_SECRET_999" not in redacted
    assert "[REDACTED]" in redacted


def test_redact_error_scrubs_query_params_userinfo_and_headers():
    msg = (
        "GET https://alice:s3cr3tpass@api.example.com/markets/historical/BDIY:IND"
        "?c=guest_cred_123&f=json&api_key=my_api_key_456&id=DEXINUS "
        "Authorization: Bearer tok_live_9876543210 "
        '{"token": "tok_json_112233", "password": "pw_value_99"}'
    )
    redacted = redact_error(msg)

    for sensitive in (
        "alice:s3cr3tpass",
        "guest_cred_123",
        "my_api_key_456",
        "tok_live_9876543210",
        "tok_json_112233",
        "pw_value_99",
    ):
        assert sensitive not in redacted
    assert "https://[REDACTED]@api.example.com/markets/historical/BDIY:IND" in redacted
    assert "id=DEXINUS" in redacted
    assert "[PATH]" not in redacted


def test_redact_error_scrubs_paths_tracebacks_and_truncates():
    win_path = r"C:\Users\operator\SIH_Freight-Forecasting\backend\data\cache.db"
    posix_path = "/home/ubuntu/SIH_Freight-Forecasting/backend/secrets.json"
    backend_path = str(config.BACKEND_ROOT / "data" / "snapshot.json")
    raw = (
        "Traceback (most recent call last):\n"
        f'  File "{win_path}", line 42, in fetch\n'
        '    raise RuntimeError("bad")\n'
        f"RuntimeError: cannot open {posix_path} or {backend_path} " + ("x" * 400)
    )
    redacted = redact_error(raw, max_length=120)

    assert "Traceback" not in redacted
    assert win_path not in redacted
    assert posix_path not in redacted
    assert backend_path not in redacted
    assert "[PATH]" in redacted
    assert "\n" not in redacted
    assert len(redacted) <= 120
    assert redacted.endswith("...")


def test_format_safe_error_preserves_benign_diagnostic_text():
    err = RuntimeError("simulated outage")
    formatted = format_safe_error(err)
    assert formatted == "RuntimeError: simulated outage"


def test_http_get_redacts_http_and_url_errors(monkeypatch: pytest.MonkeyPatch):
    secret = "TOPSECRET_12345"
    monkeypatch.setenv("TRADINGECONOMICS_KEY", secret)
    monkeypatch.setattr(config, "OFFLINE_MODE", False)

    def fake_urlopen_http(req, timeout=15):  # noqa: ARG001
        raise urllib.error.HTTPError(
            req.full_url,
            403,
            "Forbidden",
            hdrs=Message(),
            fp=io.BytesIO(b"forbidden"),
        )

    monkeypatch.setattr(base.urllib.request, "urlopen", fake_urlopen_http)
    with pytest.raises(RuntimeError) as exc_info:
        http_get("https://api.tradingeconomics.com/markets/historical/BDIY:IND", {"c": secret, "f": "json"})

    msg = str(exc_info.value)
    assert secret not in msg
    assert "HTTP 403" in msg
    assert "c=[REDACTED]" in msg
    assert exc_info.value.__cause__ is None

    def fake_urlopen_url(req, timeout=15):  # noqa: ARG001
        raise urllib.error.URLError(f"timed out calling {req.full_url}")

    monkeypatch.setattr(base.urllib.request, "urlopen", fake_urlopen_url)
    with pytest.raises(RuntimeError) as url_exc_info:
        http_get("https://api.tradingeconomics.com/markets/historical/BDIY:IND", {"c": secret})

    url_msg = str(url_exc_info.value)
    assert secret not in url_msg
    assert "network error" in url_msg
    assert url_exc_info.value.__cause__ is None


def test_safe_fetch_redacts_outcome_and_logs(
    conn, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
):
    secret = "SECRET_ADAPTER_XYZ"
    monkeypatch.setenv("FRED_API_KEY", secret)

    class LeakyAdapter(SourceAdapter):
        name = "baltic"
        source_label = "leaky"
        is_proxy = True

        def fetch(self):
            raise RuntimeError(
                rf"failed at C:\Users\dev\repo\secret.py calling https://fred.stlouisfed.org/?api_key={secret}"
            )

    with caplog.at_level(logging.WARNING):
        outcome = LeakyAdapter().safe_fetch(conn)

    assert outcome.is_stale is True
    assert outcome.error is not None
    assert secret not in outcome.error
    assert r"C:\Users\dev" not in outcome.error
    assert "[REDACTED]" in outcome.error
    assert "[PATH]" in outcome.error

    assert secret not in caplog.text
    assert r"C:\Users\dev" not in caplog.text


def test_redacting_log_filter_scrubs_child_logger_args(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
):
    secret = "CHILD_LOG_SECRET_888"
    monkeypatch.setenv("API_TOKEN", secret)

    logger = logging.getLogger("data.adapters.test")
    with caplog.at_level(logging.WARNING):
        logger.warning("request failed with token=%s at /home/app/run.py", secret)

    assert secret not in caplog.text
    assert "/home/app/run.py" not in caplog.text
    assert "[REDACTED]" in caplog.text
    assert "[PATH]" in caplog.text

    # Direct filter invocation remains idempotent and safe with custom filters.
    flt = RedactingLogFilter()
    record = logging.LogRecord("custom", logging.WARNING, "x.py", 1, "Bearer %s", ("abc123456",), None)
    assert flt.filter(record) is True
    assert "abc123456" not in record.getMessage()
