"""POST /api/contract - spot versus consecutive voyage charter."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.deps import AppState, get_state
from app.schemas import ContractRequest, ContractResponse, MultiPortRequest
from app.services import chartering

router = APIRouter(prefix="/api", tags=["contract"])


@router.post("/contract", response_model=ContractResponse)
def post_contract(req: ContractRequest, state: AppState = Depends(get_state)) -> ContractResponse:
    """Price a multi-voyage programme across Spot, CVC, and Period Time Charter."""
    return chartering.evaluate_contract(state, req)


@router.post("/contract/multiport")
def post_multiport(req: MultiPortRequest, state: AppState = Depends(get_state)) -> dict[str, Any]:
    """Compare single-port discharge against splitting cargo across two ports."""
    return chartering.evaluate_multiport_programme(state, req)
