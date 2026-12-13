"""Chartering decision services: vessel matching, Spot vs CVC vs PTC, and splits."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app import costing
from app.deps import AppState, utcnow
from app.errors import NotFoundError, ValidationDomainError
from app.rates import P80_Z, RateCurve, build_rate_curve
from app.reference import (
    DISCHARGE_PORTS_BY_ID,
    VESSEL_CLASSES,
    berth_port_name,
    resolve_port_key,
)
from app.repository import ObservationRepository
from app.schemas import (
    ContractRequest,
    ContractResponse,
    EvaluateRequest,
    MatchRequest,
    MatchResponse,
    MultiPortRequest,
)
from data.ports import schema as berth_schema
from data.ports.resolver import Outcome, resolve_berth

#: All-tide beats tide-bound beats rejected.
_MATCH_RANK = {
    Outcome.ACCEPT_ALL_TIDE.value: 0,
    Outcome.ACCEPT_HIGH_TIDE_ONLY.value: 1,
    Outcome.REJECT.value: 2,
}

#: Legacy evaluator port code -> FreightIQ port id.
CODE_TO_PORT: dict[str, str] = {
    "PPA": "paradip",
    "VIZAG": "vizag",
    "GANGAVARAM": "gangavaram",
    "GOPALPUR": "gopalpur",
    "DHAMRA": "dhamra",
    "SAGAR_SANDHEADS": "sagar-sandheads",
    "HALDIA": "haldia",
    "HAY_POINT": "abbot-point",
    "NEWCASTLE": "newcastle",
    "TABONEO": "kalimantan",
    "BANJARMASIN": "balikpapan",
    "MAPUTO": "beira",
    "BEIRA_NACALA": "nacala",
    "NORFOLK": "hampton-roads",
    "BALTIMORE": "hampton-roads",
}

PORT_TO_CODE: dict[str, str] = {}
for _code, _pid in CODE_TO_PORT.items():
    PORT_TO_CODE.setdefault(_pid, _code)

VESSEL_BY_CODE: dict[str, str] = {
    "HANDYSIZE": "Handysize",
    "SUPRAMAX": "Supramax",
    "PANAMAX": "Panamax",
    "CAPESIZE": "Capesize",
}


@dataclass(frozen=True)
class PricedProgramme:
    """Shared pricing output consumed by both /api/contract and /api/evaluate."""

    evaluation: dict[str, Any]
    voyage_rates: list[float]
    voyage_sd: list[float]
    lighterage: Any


def resolve_bunker_price(repo: ObservationRepository, override_usd: float | None = None) -> float:
    """Use caller-supplied bunker price or fall back to cached Singapore VLSFO."""
    if override_usd is not None:
        return override_usd
    cached = repo.latest_value("bunker.vlsfo.singapore")
    return cached if cached is not None else costing.BUNKER_BASIS_USD


def sample_voyage_rates(
    curve: RateCurve,
    round_trip_days: float,
    num_voyages: int,
) -> tuple[list[float], list[float]]:
    """Sample mean freight rate and uncertainty at each departure day offset."""
    departures = [round(i * round_trip_days) for i in range(num_voyages)]
    means: list[float] = []
    sds: list[float] = []
    for day in departures:
        mean, sd = curve.at(day)
        means.append(mean)
        sds.append(sd)
    return means, sds


def price_voyage_programme(
    state: AppState,
    *,
    load_port_id: str,
    discharge_port_id: str,
    vessel_class: str,
    cargo_tonnes: float,
    num_voyages: int,
    cvc_discount_pct: float,
    commodity: str,
    bunker_price_usd: float | None = None,
    demurrage_usd_per_day: float = costing.DEFAULT_DEMURRAGE_USD_PER_DAY,
    use_observed_wait: bool = True,
) -> PricedProgramme:
    """Resolve berth turnaround, sample departure-spaced rates, and cost the programme."""
    repo = state.repository()
    port = DISCHARGE_PORTS_BY_ID.get(discharge_port_id)
    if port is None:
        raise ValidationDomainError(f"unknown discharge port {discharge_port_id!r}")

    resolved_bunker = resolve_bunker_price(repo, bunker_price_usd)
    observed_wait: float | None = None
    if use_observed_wait:
        observed_wait = repo.latest_value(f"congestion.{berth_port_name(port.id)}.wait_days")

    curve = build_rate_curve(state, vessel_class, steps=num_voyages * 90 + 30)
    resolution = costing.plan_call(port.id, commodity, vessel_class, cargo_tonnes)
    call = costing.call_economics(resolution)
    profile = costing.build_profile(load_port_id, port, vessel_class, cargo_tonnes, call, observed_wait)
    voyage_rates, voyage_sd = sample_voyage_rates(curve, profile.round_trip_days, num_voyages)

    evaluation = costing.evaluate(
        load_port_id=load_port_id,
        discharge_port_id=port.id,
        vessel_class=vessel_class,
        cargo_tonnes=cargo_tonnes,
        num_voyages=num_voyages,
        bunker_price_usd=resolved_bunker,
        demurrage_usd_per_day=demurrage_usd_per_day,
        cvc_discount_pct=cvc_discount_pct,
        market_rate_usd_per_t=curve.market_rate,
        voyage_rates=voyage_rates,
        voyage_rate_sd=voyage_sd,
        commodity=commodity,
        observed_wait_days=observed_wait,
    )
    return PricedProgramme(
        evaluation=evaluation,
        voyage_rates=voyage_rates,
        voyage_sd=voyage_sd,
        lighterage=resolution.lighterage,
    )


def evaluate_contract(state: AppState, req: ContractRequest) -> ContractResponse:
    """Price Spot vs CVC vs Period Time Charter over a multi-voyage programme."""
    priced = price_voyage_programme(
        state,
        load_port_id=req.load_port_id,
        discharge_port_id=req.discharge_port_id,
        vessel_class=req.vessel_class,
        cargo_tonnes=req.cargo_tonnes,
        num_voyages=req.num_voyages,
        cvc_discount_pct=req.cvc_discount_pct,
        commodity=req.commodity,
        bunker_price_usd=req.bunker_price_usd,
        demurrage_usd_per_day=req.demurrage_usd_per_day,
        use_observed_wait=True,
    )
    return ContractResponse(
        as_of=utcnow(),
        sources_stale=state.repository().stale_sources(),
        **priced.evaluation,
    )


def evaluate_multiport_programme(state: AppState, req: MultiPortRequest) -> dict[str, Any]:
    """Compare single-port discharge against a two-port split discharge."""
    repo = state.repository()
    curve = build_rate_curve(state, req.vessel_class, steps=120)
    rate = req.rate_usd_per_t if req.rate_usd_per_t is not None else curve.market_rate
    bunker = resolve_bunker_price(repo, req.bunker_price_usd)

    try:
        result = costing.evaluate_multiport(
            load_port_id=req.load_port_id,
            discharge_port_ids=req.discharge_port_ids,
            vessel_class=req.vessel_class,
            total_tonnes=req.total_tonnes,
            commodity=req.commodity,
            rate_usd_per_t=rate,
            bunker_price_usd=bunker,
            demurrage_usd_per_day=req.demurrage_usd_per_day,
        )
    except ValueError as exc:
        raise ValidationDomainError(str(exc)) from exc

    result["as_of"] = utcnow()
    result["sources_stale"] = repo.stale_sources()
    return result


def evaluate_legacy_programme(state: AppState, req: EvaluateRequest) -> dict[str, Any]:
    """Compatibility wrapper translating evaluator codes into the costing engine."""
    vessel_class = VESSEL_BY_CODE.get(req.vessel_code.upper())
    if vessel_class is None:
        raise ValidationDomainError(f"unknown vessel code {req.vessel_code!r}")

    origin = CODE_TO_PORT.get(req.origin_code.upper())
    destination = CODE_TO_PORT.get(req.destination_code.upper())
    if origin is None or destination is None:
        raise ValidationDomainError("unknown origin or destination code")

    priced = price_voyage_programme(
        state,
        load_port_id=origin,
        discharge_port_id=destination,
        vessel_class=vessel_class,
        cargo_tonnes=req.cargo_tonnage,
        num_voyages=req.num_voyages,
        cvc_discount_pct=req.cvc_discount_pct,
        commodity="thermal_coal",
        use_observed_wait=False,
    )
    result = priced.evaluation
    rates = priced.voyage_rates
    sds = priced.voyage_sd

    usd = costing.USD_INR
    spot_usd = result["spot_total_cr"] * costing.CRORE / usd
    cvc_usd = result["cvc_total_cr"] * costing.CRORE / usd

    p10 = [round(r - P80_Z * sd, 3) for r, sd in zip(rates, sds, strict=True)]
    p90 = [round(r + P80_Z * sd, 3) for r, sd in zip(rates, sds, strict=True)]
    non_freight_usd = spot_usd - sum(rates) * req.cargo_tonnage

    plan = priced.lighterage
    return {
        "cargo_tonnage": req.cargo_tonnage,
        "num_voyages": req.num_voyages,
        "cvc_discount_pct": req.cvc_discount_pct,
        "is_cvc_favorable": result["delta_cr"] >= 0,
        "locked_cvc_rate": result["locked_rate_usd_per_t"],
        "average_spot_rate": result["forecast_avg_usd_per_t"],
        "spot_total_usd": round(spot_usd, 2),
        "cvc_total_usd": round(cvc_usd, 2),
        "base_case_delta_usd": round(spot_usd - cvc_usd, 2),
        "base_case_delta_inr": round((spot_usd - cvc_usd) * usd, 2),
        "base_case_delta_cr": result["delta_cr"],
        "breakeven_spot_rate": result["break_even_usd_per_t"],
        "breakeven_probability_pct": round(result["prob_spot_wins"] * 100, 2),
        "headline_summary": result["headline"],
        "p10_spot_total_usd": round(sum(p10) * req.cargo_tonnage + non_freight_usd, 2),
        "p90_spot_total_usd": round(sum(p90) * req.cargo_tonnage + non_freight_usd, 2),
        "p10_rates": p10,
        "p50_rates": [round(r, 3) for r in rates],
        "p90_rates": p90,
        "voyages": [
            {
                "voyage_number": v["voyage_number"],
                "spot_freight_rate": v["spot_freight_rate"],
                "spot_freight_cost": v["spot_freight_cost"],
                "cvc_freight_rate": v["cvc_freight_rate"],
                "cvc_freight_cost": v["cvc_freight_cost"],
                "bunker_adj_cost": v["bunker_adj_cost"],
                "port_charges": v["port_charges"],
                "wait_days": v["wait_days"],
                "demurrage_cost": v["demurrage_cost"],
                "lighterage_tonnage": v["lighterage_tonnage"],
                "lighterage_cost": v["lighterage_cost"],
                "spot_voyage_total": v["spot_voyage_total"],
                "cvc_voyage_total": v["cvc_voyage_total"],
                "voyage_savings": v["voyage_savings"],
                "p10_spot_rate": p10[i],
                "p90_spot_rate": p90[i],
            }
            for i, v in enumerate(result["voyages"])
        ],
        "lighterage_plan": {
            "is_required": plan is not None,
            "location": plan.node_name if plan else None,
            "excess_draft": (
                round(costing.laden_draft_at(vessel_class, req.cargo_tonnage) - plan.resulting_draft_m, 2)
                if plan
                else 0.0
            ),
            "lightered_tonnage": round(plan.tonnes_to_lighten, 1) if plan else 0.0,
            "retained_tonnage": (
                round(req.cargo_tonnage - plan.tonnes_to_lighten, 1) if plan else req.cargo_tonnage
            ),
            "lighterage_cost": round(plan.cost_usd, 2) if plan else 0.0,
            "time_penalty_days": round(plan.added_days, 2) if plan else 0.0,
            "warning_message": plan.narrative if plan else (result["blocked_reason"] or None),
        },
        "berth": result.get("berth"),
        "as_of": utcnow(),
        "sources_stale": state.repository().stale_sources(),
    }


def match_vessels_for_port(state: AppState, req: MatchRequest) -> MatchResponse:
    """Evaluate berth feasibility across all four vessel classes for a discharge call."""
    port_id, berth_port = resolve_port_key(req.discharge_port_id)
    if not berth_schema.berths_for_port(berth_port) and not berth_schema.nodes_for_port(berth_port):
        raise NotFoundError(f"no berth data for {req.discharge_port_id!r}")

    commodity = berth_schema.normalise_commodity(req.commodity)
    recommendations: list[dict[str, Any]] = []

    for cls in VESSEL_CLASSES:
        spec = costing.VESSEL_SPECS[cls]
        draft = req.vessel_draft_m or costing.laden_draft_at(cls, req.cargo_tonnes)
        resolution = resolve_berth(
            berth_port,
            commodity,
            draft,
            req.cargo_tonnes,
            loa_m=spec.loa_m,
            beam_m=spec.beam_m,
        )
        curve = build_rate_curve(state, cls, steps=90)
        recommendations.append(
            {
                "vessel_class": cls,
                "outcome": resolution.outcome.value,
                "reason": resolution.reason,
                "laden_draft_m": round(draft, 2),
                "berth": resolution.berth.to_dict() if resolution.berth else None,
                "turnaround_days": (
                    round(resolution.turnaround_days, 2) if resolution.turnaround_days else None
                ),
                "estimated_rate_usd_per_t": (round(curve.market_rate, 3) if curve.market_rate > 0 else None),
                "lighterage": resolution.lighterage.to_dict() if resolution.lighterage else None,
                "considered": [c.to_dict() for c in resolution.checks],
            }
        )

    recommendations.sort(
        key=lambda r: (
            _MATCH_RANK[r["outcome"]],
            r["turnaround_days"] if r["turnaround_days"] is not None else 1e9,
        )
    )

    return MatchResponse(
        discharge_port_id=port_id,
        discharge_port_name=berth_port,
        commodity=commodity,
        cargo_tonnes=req.cargo_tonnes,
        as_of=utcnow(),
        sources_stale=state.repository().stale_sources(),
        provenance=berth_schema.provenance_summary(),
        recommendations=recommendations,
    )
