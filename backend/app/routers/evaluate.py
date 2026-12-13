"""Compatibility surface for the Evaluate page."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.deps import AppState, get_state
from app.schemas import EvaluateRequest
from app.services import chartering, market_data

router = APIRouter(prefix="/api", tags=["evaluate"])


@router.get("/ports/catalog")
def ports_catalog() -> list[dict[str, Any]]:
    """Flat port list in the evaluator page's expected shape."""
    return market_data.get_ports_catalog()


@router.post("/evaluate")
def post_evaluate(req: EvaluateRequest, state: AppState = Depends(get_state)) -> dict[str, Any]:
    """Spot versus CVC, in the evaluator page's response shape."""
    return chartering.evaluate_legacy_programme(state, req)
