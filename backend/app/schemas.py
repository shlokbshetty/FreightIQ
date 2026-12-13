"""Request and response models."""

from __future__ import annotations

import math
from typing import Literal

from pydantic import BaseModel, Field, field_validator

VesselClassName = Literal["Handysize", "Supramax", "Panamax", "Capesize"]

VALID_SCENARIO_KEYS = frozenset({"bdi", "bunker", "coal", "iron_ore", "usdinr", "monsoon"})


def _strip_non_empty(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} must not be empty")
    return cleaned


# ── /api/forecast ─────────────────────────────────────────────────────────────


class ForecastRequest(BaseModel):
    vessel_class: VesselClassName = "Supramax"
    horizon_days: Literal[30, 90, 180] = 90
    history_days: int = Field(180, ge=30, le=1095)
    #: Optional what-if overrides on the exogenous regressors, in natural units.
    #: ``{"bunker": 800}`` reprices the forecast at eight hundred dollar fuel.
    scenario: dict[str, float] | None = None

    @field_validator("scenario")
    @classmethod
    def _validate_scenario(cls, value: dict[str, float] | None) -> dict[str, float] | None:
        if value is None:
            return None
        cleaned: dict[str, float] = {}
        for raw_key, raw_val in value.items():
            key = raw_key.strip().lower()
            if key not in VALID_SCENARIO_KEYS:
                allowed = ", ".join(sorted(VALID_SCENARIO_KEYS))
                raise ValueError(f"unsupported scenario key {raw_key!r}; expected one of: {allowed}")
            num = float(raw_val)
            if not math.isfinite(num):
                raise ValueError(f"scenario[{key!r}] must be a finite number")
            if key == "monsoon":
                if not (0.0 <= num <= 1.0):
                    raise ValueError("scenario['monsoon'] must be between 0 and 1")
            elif num <= 0.0:
                raise ValueError(f"scenario[{key!r}] must be greater than 0")
            cleaned[key] = num
        return cleaned


class SeriesPoint(BaseModel):
    date: str
    value: float


class IntervalPoint(BaseModel):
    date: str
    lower: float
    upper: float


class Driver(BaseModel):
    feature: str
    contribution: float
    key: str | None = None
    coefficient: float | None = None


class Accuracy(BaseModel):
    mape: float | None = None
    rmse: float | None = None
    folds: int | None = None
    horizon_days: int | None = None
    backtest: str | None = None


class ForecastResponse(BaseModel):
    vessel_class: VesselClassName
    unit: str = "USD/tonne"
    history: list[SeriesPoint]
    forecast: list[SeriesPoint]
    intervals: dict[str, list[IntervalPoint]]
    drivers: list[Driver]
    accuracy: Accuracy
    as_of: str
    sources_stale: list[str]
    model: str
    notes: list[str] = Field(default_factory=list)
    driver_baselines: dict[str, float] = Field(default_factory=dict)


class ForecastVsActualPoint(BaseModel):
    origin_date: str
    target_date: str
    actual: float
    predicted: float
    p80_lower: float
    p80_upper: float
    baseline_predicted: float
    error: float
    abs_pct_error: float
    in_p80: bool


class ForecastAccuracyMetrics(BaseModel):
    mae: float | None = None
    rmse: float | None = None
    mape: float | None = None
    coverage_80_pct: float | None = None
    baseline_mape: float | None = None
    beats_baseline: bool | None = None
    sample_count: int = 0


class AccuracyTrackingResponse(BaseModel):
    vessel_class: VesselClassName
    horizon_days: int
    model: str
    points: list[ForecastVsActualPoint]
    metrics: ForecastAccuracyMetrics
    tracked_snapshots_count: int = 0
    tracked_snapshots: list[dict] = Field(default_factory=list)
    as_of: str


# ── /api/match ────────────────────────────────────────────────────────────────

BerthOutcome = Literal["ACCEPT_ALL_TIDE", "ACCEPT_HIGH_TIDE_ONLY", "REJECT"]


class MatchRequest(BaseModel):
    #: Slug ("vizag") or berth-table name ("Visakhapatnam"); both resolve.
    discharge_port_id: str = Field(..., min_length=1, max_length=64)
    cargo_tonnes: int = Field(..., gt=0, le=400_000)
    load_port_id: str | None = None
    commodity: str = Field("thermal_coal", min_length=1, max_length=64)
    #: Evaluate one stated draft instead of the class default.
    vessel_draft_m: float | None = Field(None, gt=0, le=30)

    @field_validator("discharge_port_id", "commodity")
    @classmethod
    def _strip_required(cls, value: str, info) -> str:
        return _strip_non_empty(value, str(info.field_name))


class Provenance(BaseModel):
    source_url: str | None = None
    source_date: str | None = None


class BerthCheckOut(BaseModel):
    berth_id: str
    berth_name: str
    outcome: BerthOutcome
    reason: str
    draft_headroom_m: float | None = None
    provenance: Provenance = Field(default_factory=Provenance)


class LighterageOut(BaseModel):
    node_id: str
    node_name: str
    tonnes_to_lighten: float
    barge_trips: int
    added_days: float
    cost_usd: float
    resulting_draft_m: float
    onward_berth_id: str | None
    onward_outcome: BerthOutcome
    narrative: str
    provenance: Provenance = Field(default_factory=Provenance)


class VesselVerdict(BaseModel):
    vessel_class: VesselClassName
    outcome: BerthOutcome
    reason: str
    laden_draft_m: float
    berth: dict | None = None
    turnaround_days: float | None = None
    estimated_rate_usd_per_t: float | None = None
    lighterage: LighterageOut | None = None
    considered: list[BerthCheckOut] = Field(default_factory=list)


class MatchResponse(BaseModel):
    discharge_port_id: str
    discharge_port_name: str
    commodity: str
    cargo_tonnes: int
    as_of: str
    sources_stale: list[str]
    provenance: dict
    recommendations: list[VesselVerdict]


# ── /api/contract ─────────────────────────────────────────────────────────────


class ContractRequest(BaseModel):
    load_port_id: str = Field("newcastle", min_length=1, max_length=64)
    discharge_port_id: str = Field("paradip", min_length=1, max_length=64)
    commodity: str = Field("thermal_coal", min_length=1, max_length=64)
    vessel_class: VesselClassName = "Supramax"
    cargo_tonnes: int = Field(55_000, gt=0, le=400_000)
    num_voyages: int = Field(4, ge=1, le=12)
    bunker_price_usd: float | None = Field(None, gt=0, le=5_000)
    demurrage_usd_per_day: float = Field(22_000, ge=0, le=500_000)
    cvc_discount_pct: float = Field(5.0, ge=0, le=40)

    @field_validator("load_port_id", "discharge_port_id", "commodity")
    @classmethod
    def _strip_required(cls, value: str, info) -> str:
        return _strip_non_empty(value, str(info.field_name))


class ContractLineItem(BaseModel):
    label: str
    spot_cr: float
    cvc_cr: float
    note: str | None = None


class EvaluateRequest(BaseModel):
    """The evaluator page's request shape, kept as it was written."""

    cargo_tonnage: float = Field(..., ge=1_000, le=500_000)
    origin_code: str = Field(..., min_length=1, max_length=64)
    destination_code: str = Field(..., min_length=1, max_length=64)
    vessel_code: str = Field(..., min_length=1, max_length=32)
    num_voyages: int = Field(4, ge=1, le=12)
    cvc_discount_pct: float = Field(5.0, ge=0.0, le=15.0)

    @field_validator("origin_code", "destination_code", "vessel_code")
    @classmethod
    def _strip_required(cls, value: str, info) -> str:
        return _strip_non_empty(value, str(info.field_name))


class MultiPortRequest(BaseModel):
    load_port_id: str = Field("newcastle", min_length=1, max_length=64)
    discharge_port_ids: list[str] = Field(
        default_factory=lambda: ["gangavaram", "haldia"],
        min_length=2,
        max_length=2,
    )
    vessel_class: VesselClassName = "Panamax"
    commodity: str = Field("thermal_coal", min_length=1, max_length=64)
    total_tonnes: int = Field(72_000, gt=0, le=400_000)
    rate_usd_per_t: float | None = Field(None, gt=0, le=500)
    bunker_price_usd: float | None = Field(None, gt=0, le=5_000)
    demurrage_usd_per_day: float = Field(22_000, ge=0, le=500_000)

    @field_validator("load_port_id", "commodity")
    @classmethod
    def _strip_required(cls, value: str, info) -> str:
        return _strip_non_empty(value, str(info.field_name))

    @field_validator("discharge_port_ids")
    @classmethod
    def _validate_discharge_ports(cls, value: list[str]) -> list[str]:
        cleaned = [_strip_non_empty(port, "discharge_port_ids") for port in value]
        if len(set(cleaned)) != len(cleaned):
            raise ValueError("discharge_port_ids must contain distinct ports")
        return cleaned


class ContractResponse(BaseModel):
    route: str
    vessel_class: VesselClassName
    num_voyages: int
    spot_total_cr: float
    cvc_total_cr: float
    delta_cr: float
    break_even_usd_per_t: float
    prob_spot_wins: float
    locked_rate_usd_per_t: float
    market_rate_usd_per_t: float
    forecast_avg_usd_per_t: float
    line_items: list[ContractLineItem]
    lighterage_tonnes: float
    blocked_reason: str | None
    #: Which berth she goes to, the tide verdict, and where that came from.
    berth: dict | None = None
    #: Period time charter priced over the same programme.
    ptc: dict | None = None
    #: "spot", "cvc" or "ptc".
    cheapest_structure: str | None = None
    voyages: list[dict] = Field(default_factory=list)
    band: dict | None = None
    rate_distribution: dict | None = None
    profile: dict | None = None
    headline: str
    as_of: str
    sources_stale: list[str]


# ── /api/data/status ──────────────────────────────────────────────────────────


class SourceStatus(BaseModel):
    source: str
    last_fetched: str | None
    last_success: str | None
    is_stale: bool
    age_minutes: float | None
    row_count: int
    error: str | None
    #: True when the series stands in for something it is not. The Baltic feed
    #: is a CFD quote, not the licensed index; bunkers are indicative levels,
    #: not broker quotes. The UI is expected to label these.
    is_proxy: bool = False
    source_label: str | None = None
    notes: list[str] = Field(default_factory=list)


class DataStatusResponse(BaseModel):
    as_of: str
    offline_mode: bool
    stale_after_minutes: int
    snapshot_provenance: str | None
    sources: list[SourceStatus]


# ── /api/data/upload ──────────────────────────────────────────────────────────


class CsvUploadRequest(BaseModel):
    filename: str = Field(..., min_length=1, max_length=120)
    csv_text: str = Field(..., min_length=1, max_length=500_000)
    dry_run: bool = False

    @field_validator("filename")
    @classmethod
    def _strip_filename(cls, value: str) -> str:
        return _strip_non_empty(value, "filename")


class CsvRowError(BaseModel):
    row: int
    message: str


class CsvUploadResponse(BaseModel):
    filename: str
    schema_detected: Literal["metric_series", "bunker_vlsfo", "unknown"]
    dry_run: bool
    valid_rows: int
    invalid_rows: int
    written: int
    metrics_affected: list[str]
    derived_rates_updated: int = 0
    errors: list[CsvRowError] = Field(default_factory=list)
    as_of: str


# ── /api/alerts ───────────────────────────────────────────────────────────────


class AlertItem(BaseModel):
    id: str
    category: Literal["market", "cost", "congestion", "weather"]
    severity: Literal["high", "medium", "low"]
    title: str
    detail: str
    metric: str
    current_value: float
    z_score: float | None = None
    pct_change_5d: float | None = None
    observed_at: str | None = None
    source: str
    is_proxy: bool = False


class AlertsResponse(BaseModel):
    as_of: str
    z_threshold: float
    pct_threshold: float
    total: int
    high_count: int
    alerts: list[AlertItem]
    sources_stale: list[str]
