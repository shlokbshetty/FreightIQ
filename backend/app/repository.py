"""Data-access repository wrapping the SQLite observation cache."""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence
from typing import Any

from app import config
from data import cache


class ObservationRepository:
    """Read-only repository used by services and request handlers."""

    def __init__(self, conn: sqlite3.Connection, stale_after_minutes: int | None = None) -> None:
        self.conn = conn
        self._stale_after_minutes = stale_after_minutes

    @property
    def stale_after_minutes(self) -> int:
        if self._stale_after_minutes is not None:
            return self._stale_after_minutes
        return config.STALE_AFTER_MINUTES

    def latest_observation(self, metric: str) -> sqlite3.Row | None:
        return cache.latest_observation(self.conn, metric)

    def latest_value(self, metric: str) -> float | None:
        row = self.latest_observation(metric)
        return float(row["value"]) if row is not None else None

    def read_observations(
        self,
        metrics: Sequence[str] | None = None,
        since: str | None = None,
    ) -> list[sqlite3.Row]:
        return cache.read_observations(self.conn, metrics=metrics, since=since)

    def known_metrics(self) -> list[str]:
        return cache.known_metrics(self.conn)

    def read_status(self) -> list[dict[str, Any]]:
        return cache.read_status(self.conn, self.stale_after_minutes)

    def stale_sources(self) -> list[str]:
        return cache.stale_sources(self.conn, self.stale_after_minutes)

    def proxy_adapters(self) -> set[str]:
        return {s["source"] for s in self.read_status() if s["is_proxy"]}

    def port_live_congestion(self, berth_port: str) -> dict[str, Any]:
        wait = self.latest_observation(f"congestion.{berth_port}.wait_days")
        anchored = self.latest_observation(f"congestion.{berth_port}.vessels_at_anchor")
        anchor_or_wait = wait or anchored
        return {
            "wait_days": round(float(wait["value"]), 2) if wait else None,
            "vessels_at_anchor": int(anchored["value"]) if anchored else None,
            "observed_at": anchor_or_wait["timestamp"] if anchor_or_wait else None,
            "source": anchor_or_wait["source"] if anchor_or_wait else None,
        }

    def save_forecast_snapshots(
        self,
        rows: Sequence[tuple[str, str, str, int, float, float, float, str]],
    ) -> int:
        return cache.write_forecast_snapshots(self.conn, rows)

    def read_forecast_vs_actual(self, vessel_class: str, limit: int = 180) -> list[dict[str, Any]]:
        return cache.read_forecast_vs_actual(self.conn, vessel_class, limit=limit)
