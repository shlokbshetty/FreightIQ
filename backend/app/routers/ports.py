"""GET /api/ports - berth-level reference data with per-row provenance."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.deps import get_repo
from app.repository import ObservationRepository
from app.services import market_data

router = APIRouter(prefix="/api", tags=["reference"])


@router.get("/ports")
def get_ports(repo: ObservationRepository = Depends(get_repo)) -> dict[str, Any]:
    """Every discharge port, its berths, and where each number came from."""
    return market_data.get_ports_overview(repo)


@router.get("/ports/{port_key}/berths")
def get_berths(port_key: str) -> dict[str, Any]:
    """Berths for one port. Every row carries its own source URL and date."""
    return market_data.get_port_berths(port_key)
