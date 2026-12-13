"""Runtime configuration.

Everything tunable is read from the environment so nothing sensitive is
committed. No key is required to run the app: every source used here is either
free and unauthenticated, or degrades to the committed snapshot.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_ROOT / "data"
MODEL_DIR = BACKEND_ROOT / "models"
REFERENCE_DIR = DATA_DIR / "reference"
PORTS_DIR = DATA_DIR / "ports"


def _flag(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int, *, minimum: int = 1) -> int:
    try:
        parsed = int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default
    return parsed if parsed >= minimum else default


def _float(name: str, default: float, *, minimum: float = 1e-6) -> float:
    try:
        parsed = float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default
    return parsed if parsed >= minimum else default


@dataclass(frozen=True)
class Settings:
    """Validated runtime settings loaded from environment variables."""

    backend_root: Path
    data_dir: Path
    model_dir: Path
    reference_dir: Path
    ports_dir: Path
    cache_db: Path
    snapshot_file: Path
    metrics_file: Path
    bunker_csv: Path
    congestion_file: Path
    corridors_file: Path
    ais_file: Path
    berths_csv: Path
    lighterage_csv: Path
    env: str
    log_level: str
    log_format: str
    scheduler_enabled: bool
    refresh_interval_minutes: int
    refresh_on_startup: bool
    offline_mode: bool
    stale_after_minutes: int
    http_timeout_seconds: int
    cors_origins: tuple[str, ...]
    usd_inr: float


def load_settings() -> Settings:
    """Read and validate application settings from process environment."""
    log_format = os.getenv("FREIGHTIQ_LOG_FORMAT", "json").strip().lower()
    if log_format not in {"json", "text"}:
        log_format = "json"

    log_level = os.getenv("FREIGHTIQ_LOG_LEVEL", "INFO").strip().upper() or "INFO"
    env = os.getenv("FREIGHTIQ_ENV", "development").strip().lower() or "development"

    cors = tuple(
        origin.strip()
        for origin in os.getenv(
            "FREIGHTIQ_CORS_ORIGINS",
            "http://localhost:5173,http://localhost:5174,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    )

    return Settings(
        backend_root=BACKEND_ROOT,
        data_dir=DATA_DIR,
        model_dir=MODEL_DIR,
        reference_dir=REFERENCE_DIR,
        ports_dir=PORTS_DIR,
        cache_db=Path(os.getenv("FREIGHTIQ_CACHE_DB", DATA_DIR / "cache.db")),
        snapshot_file=Path(os.getenv("FREIGHTIQ_SNAPSHOT", DATA_DIR / "snapshot.json")),
        metrics_file=Path(os.getenv("FREIGHTIQ_METRICS", MODEL_DIR / "metrics.json")),
        bunker_csv=Path(os.getenv("FREIGHTIQ_BUNKER_CSV", REFERENCE_DIR / "bunker_vlsfo.csv")),
        congestion_file=Path(os.getenv("FREIGHTIQ_CONGESTION", REFERENCE_DIR / "congestion.json")),
        corridors_file=Path(os.getenv("FREIGHTIQ_CORRIDORS", REFERENCE_DIR / "corridors.json")),
        ais_file=Path(os.getenv("FREIGHTIQ_AIS_FILE", REFERENCE_DIR / "ais_positions.csv")),
        berths_csv=Path(os.getenv("FREIGHTIQ_BERTHS_CSV", PORTS_DIR / "berths.csv")),
        lighterage_csv=Path(os.getenv("FREIGHTIQ_LIGHTERAGE_CSV", PORTS_DIR / "lighterage_nodes.csv")),
        env=env,
        log_level=log_level,
        log_format=log_format,
        scheduler_enabled=_flag("FREIGHTIQ_SCHEDULER", True),
        refresh_interval_minutes=_int("FREIGHTIQ_REFRESH_MINUTES", 60, minimum=1),
        refresh_on_startup=_flag("FREIGHTIQ_REFRESH_ON_STARTUP", False),
        offline_mode=_flag("FREIGHTIQ_OFFLINE", False),
        stale_after_minutes=_int("FREIGHTIQ_STALE_MINUTES", 180, minimum=1),
        http_timeout_seconds=_int("FREIGHTIQ_HTTP_TIMEOUT", 15, minimum=1),
        cors_origins=cors,
        usd_inr=_float("FREIGHTIQ_USD_INR", 88.4, minimum=1.0),
    )


settings = load_settings()

# Module-level bindings preserved for compatibility with existing callers and tests.
CACHE_DB = settings.cache_db
SNAPSHOT_FILE = settings.snapshot_file
METRICS_FILE = settings.metrics_file
BUNKER_CSV = settings.bunker_csv
CONGESTION_FILE = settings.congestion_file
CORRIDORS_FILE = settings.corridors_file
AIS_FILE = settings.ais_file
BERTHS_CSV = settings.berths_csv
LIGHTERAGE_CSV = settings.lighterage_csv

ENV = settings.env
LOG_LEVEL = settings.log_level
LOG_FORMAT = settings.log_format
SCHEDULER_ENABLED = settings.scheduler_enabled
REFRESH_INTERVAL_MINUTES = settings.refresh_interval_minutes
REFRESH_ON_STARTUP = settings.refresh_on_startup
OFFLINE_MODE = settings.offline_mode
STALE_AFTER_MINUTES = settings.stale_after_minutes
HTTP_TIMEOUT_SECONDS = settings.http_timeout_seconds
CORS_ORIGINS = list(settings.cors_origins)
USD_INR = settings.usd_inr
