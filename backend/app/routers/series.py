"""GET /api/series - raw cached observations."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from app.deps import get_repo
from app.repository import ObservationRepository
from app.services import market_data

router = APIRouter(prefix="/api", tags=["series"])


@router.get("/series")
def get_series(
    metrics: str | None = Query(None, description="Comma-separated metric names"),
    prefix: str | None = Query(None, description="Metric namespace, e.g. 'congestion'"),
    days: int = Query(365, ge=1, le=1825),
    latest_only: bool = Query(False, description="Return just the newest point per metric"),
    repo: ObservationRepository = Depends(get_repo),
) -> dict[str, Any]:
    """Return cached observation series filtered by metric names or prefix."""
    return market_data.get_time_series(
        repo,
        metrics=metrics,
        prefix=prefix,
        days=days,
        latest_only=latest_only,
    )


@router.get("/series/metrics")
def list_metrics(repo: ObservationRepository = Depends(get_repo)) -> dict[str, Any]:
    """Every metric the cache holds, grouped by adapter namespace."""
    return market_data.list_available_metrics(repo)
