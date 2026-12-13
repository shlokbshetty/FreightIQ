"""POST /api/forecast and GET /api/forecast/accuracy."""

from __future__ import annotations

from typing import Literal, cast

from fastapi import APIRouter, Depends, HTTPException, Query

from app.deps import AppState, get_state
from app.schemas import (
    AccuracyTrackingResponse,
    ForecastRequest,
    ForecastResponse,
    VesselClassName,
)
from app.services import forecasting

router = APIRouter(prefix="/api", tags=["forecast"])


@router.post("/forecast", response_model=ForecastResponse)
def post_forecast(req: ForecastRequest, state: AppState = Depends(get_state)) -> ForecastResponse:
    """Return historical rates, horizon forecast, confidence intervals, and drivers."""
    return forecasting.generate_forecast(state, req)


@router.get("/forecast/accuracy", response_model=AccuracyTrackingResponse)
def get_forecast_accuracy(
    vessel_class: VesselClassName = Query("Supramax"),
    horizon_days: int = Query(30),
    state: AppState = Depends(get_state),
) -> AccuracyTrackingResponse:
    """Compare rolling-origin model predictions against actual observations and persistence."""
    if horizon_days not in (30, 90, 180):
        raise HTTPException(status_code=422, detail="horizon_days must be 30, 90, or 180")
    return forecasting.get_forecast_accuracy(state, vessel_class, cast(Literal[30, 90, 180], horizon_days))
