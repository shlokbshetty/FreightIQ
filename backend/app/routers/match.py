"""POST /api/match - which vessel class berths, and where."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.deps import AppState, get_state
from app.schemas import MatchRequest, MatchResponse
from app.services import chartering

router = APIRouter(prefix="/api", tags=["match"])


@router.post("/match", response_model=MatchResponse)
def post_match(req: MatchRequest, state: AppState = Depends(get_state)) -> MatchResponse:
    """Run every vessel class through the berth resolver for this cargo."""
    return chartering.match_vessels_for_port(state, req)
