"""GET /api/data/status, POST /api/data/refresh, and POST /api/data/upload."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.deps import AppState, get_state
from app.schemas import CsvUploadRequest, CsvUploadResponse, DataStatusResponse
from app.services import market_data

router = APIRouter(prefix="/api/data", tags=["data"])


@router.get("/status", response_model=DataStatusResponse)
def data_status(state: AppState = Depends(get_state)) -> DataStatusResponse:
    """Report per-source freshness, proxy flags, and startup validation notes."""
    return market_data.get_data_status(state)


@router.post("/refresh")
def refresh_now(state: AppState = Depends(get_state)) -> dict[str, Any]:
    """Trigger an immediate ingestion refresh across all registered adapters."""
    return market_data.trigger_refresh(state)


@router.post("/upload", response_model=CsvUploadResponse)
def upload_csv(req: CsvUploadRequest, state: AppState = Depends(get_state)) -> CsvUploadResponse:
    """Validate and optionally ingest user-supplied market or bunker CSV data."""
    return market_data.ingest_uploaded_csv(state, req)
