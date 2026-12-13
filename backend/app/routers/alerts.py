"""GET /api/alerts - statistical market/cost spikes, congestion, and weather disruptions."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.deps import get_repo
from app.repository import ObservationRepository
from app.schemas import AlertsResponse
from app.services import alerts

router = APIRouter(prefix="/api", tags=["alerts"])


@router.get("/alerts", response_model=AlertsResponse)
def get_alerts(
    z_threshold: float = Query(2.0, ge=1.0, le=5.0),
    pct_threshold: float = Query(8.0, ge=1.0, le=50.0),
    repo: ObservationRepository = Depends(get_repo),
) -> AlertsResponse:
    """Return active market/cost anomalies, port queue alerts, and weather warnings."""
    return alerts.compute_alerts(
        repo,
        z_threshold=z_threshold,
        pct_threshold=pct_threshold,
    )
