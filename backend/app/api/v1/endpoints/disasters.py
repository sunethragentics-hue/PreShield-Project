"""API v1 Endpoints for Multi-Disaster Simulation and Analytical Evaluation.

Exposes REST operations to:
1. GET /api/v1/disasters/profiles - List deterministic disaster profiles.
2. POST /api/v1/disasters/{disaster_type}/simulate - Generate synthetic disaster telemetry.
3. POST /api/v1/disasters/evaluate - Execute analytical pipeline on multi-disaster inputs.

Prototype Disclaimer:
Software testing endpoints using synthetic simulation data.
Does NOT provide real-world disaster warnings or emergency decision logic.
"""

from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Path, status
from pydantic import BaseModel, ConfigDict, Field

from backend.app.models.observation import Observation
from engine.baseline.models import BaselineProfile
from engine.disaster.models import DisasterProfile, DisasterType
from engine.disaster.profiles import (
    EARTHQUAKE_PROFILE,
    FLOOD_PROFILE,
    LANDSLIDE_PROFILE,
    get_disaster_profile,
)
from engine.pipeline.models import PipelineResult
from engine.pipeline.orchestrator import PREShieldPipeline
from simulator.multidisaster import (
    simulate_earthquake,
    simulate_flood,
    simulate_landslide,
)

from backend.app.api.v1.endpoints.pipeline import set_latest_result

router = APIRouter(tags=["Disasters"])
_pipeline = PREShieldPipeline()


class SimulateDisasterRequest(BaseModel):
    """Request payload to generate deterministic synthetic disaster observations."""

    site_id: str = Field(
        default="SITE_01",
        min_length=1,
        description="Monitoring site identifier.",
    )
    step_count: int = Field(
        default=4,
        ge=1,
        le=10,
        description="Number of time-series scenario progression steps to generate.",
    )
    interval_minutes: int = Field(
        default=10,
        ge=1,
        le=120,
        description="Time interval between scenario steps in minutes.",
    )

    model_config = ConfigDict(extra="forbid")


class SimulateDisasterResponse(BaseModel):
    """Response containing generated canonical observations."""

    disaster_type: DisasterType = Field(..., description="Hazard disaster type generated.")
    site_id: str = Field(..., description="Monitoring site code.")
    observation_count: int = Field(..., ge=0, description="Total observations generated.")
    observations: list[Observation] = Field(..., description="Generated Canonical Observation records.")

    model_config = ConfigDict(extra="forbid")


class DisasterEvaluateRequest(BaseModel):
    """Request payload to evaluate analytical pipeline on multi-disaster observations."""

    disaster_type: DisasterType = Field(
        default=DisasterType.FLOOD,
        description="Disaster profile to evaluate (FLOOD, LANDSLIDE, EARTHQUAKE).",
    )
    site_id: str = Field(..., min_length=1, description="Monitoring site code.")
    observations: list[Observation] = Field(
        default_factory=list,
        description="Canonical Observation records to evaluate.",
    )
    baselines: list[BaselineProfile] = Field(
        default_factory=list,
        description="Historical BaselineProfile records for anomaly detection.",
    )
    start_time: datetime = Field(..., description="Window start timestamp (UTC).")
    end_time: datetime = Field(..., description="Window end timestamp (UTC).")
    previous_state: str | None = Field(
        default=None,
        description="Optional prior state level (S0-S5) for transition validation.",
    )

    model_config = ConfigDict(extra="forbid")


class DisasterProfilesResponse(BaseModel):
    """Response payload listing all supported disaster profiles."""

    profiles: list[DisasterProfile] = Field(
        ...,
        description="List of registered disaster profiles.",
    )

    model_config = ConfigDict(extra="forbid")


@router.get(
    "/profiles",
    response_model=DisasterProfilesResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve supported disaster monitoring profiles",
)
def get_profiles() -> DisasterProfilesResponse:
    """Return all deterministic disaster profiles supported by PRE-SHIELD."""
    return DisasterProfilesResponse(
        profiles=[FLOOD_PROFILE, LANDSLIDE_PROFILE, EARTHQUAKE_PROFILE]
    )


@router.post(
    "/{disaster_type}/simulate",
    response_model=SimulateDisasterResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate synthetic disaster observations",
)
def simulate_disaster_scenario(
    disaster_type: str = Path(..., description="Disaster type: FLOOD, LANDSLIDE, or EARTHQUAKE"),
    request: SimulateDisasterRequest | None = None,
) -> SimulateDisasterResponse:
    """Generate deterministic synthetic Canonical Observation records for a disaster scenario."""
    try:
        norm_disaster = DisasterType(disaster_type.upper().strip())
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown disaster type '{disaster_type}'. Must be one of {[d.value for d in DisasterType]}.",
        )

    req = request or SimulateDisasterRequest()

    if norm_disaster == DisasterType.FLOOD:
        observations = simulate_flood(
            site_id=req.site_id,
            step_count=req.step_count,
            interval_minutes=req.interval_minutes,
        )
    elif norm_disaster == DisasterType.LANDSLIDE:
        observations = simulate_landslide(
            site_id=req.site_id,
            step_count=req.step_count,
            interval_minutes=req.interval_minutes,
        )
    elif norm_disaster == DisasterType.EARTHQUAKE:
        observations = simulate_earthquake(
            site_id=req.site_id,
            step_count=req.step_count,
            interval_minutes=req.interval_minutes,
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported disaster type '{norm_disaster}'.",
        )

    return SimulateDisasterResponse(
        disaster_type=norm_disaster,
        site_id=req.site_id,
        observation_count=len(observations),
        observations=observations,
    )


@router.post(
    "/evaluate",
    response_model=PipelineResult,
    status_code=status.HTTP_200_OK,
    summary="Evaluate analytical pipeline for disaster telemetry",
)
def evaluate_disaster_pipeline(
    request: DisasterEvaluateRequest,
) -> PipelineResult:
    """Execute the end-to-end PRE-SHIELD analytical pipeline for multi-disaster observations."""
    result = _pipeline.run(
        observations=request.observations,
        baselines=request.baselines,
        site_id=request.site_id,
        start_time=request.start_time,
        end_time=request.end_time,
        previous_state=request.previous_state,
        disaster_type=request.disaster_type,
    )
    set_latest_result(result)
    return result


@router.post(
    "/quick-demo",
    response_model=PipelineResult,
    status_code=status.HTTP_200_OK,
    summary="Run a deterministic multi-disaster demo returning a full PipelineResult",
)
def quick_disaster_demo(
    disaster_type: str = "FLOOD",
    site_id: str = "demo-site-01",
    step_count: int = 4,
) -> PipelineResult:
    """Generate synthetic observations for the selected disaster type and run the full
    PRE-SHIELD analytical pipeline, returning a PipelineResult for dashboard demonstration.

    Prototype disclaimer: Software testing endpoint using deterministic synthetic data.
    Does NOT provide real-world emergency warnings or disaster-response decisions.
    """
    try:
        norm_disaster = DisasterType(disaster_type.upper().strip())
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown disaster type '{disaster_type}'. Must be one of {[d.value for d in DisasterType]}.",
        )

    step_count = max(1, min(step_count, 10))

    if norm_disaster == DisasterType.FLOOD:
        observations = simulate_flood(site_id=site_id, step_count=step_count)
    elif norm_disaster == DisasterType.LANDSLIDE:
        observations = simulate_landslide(site_id=site_id, step_count=step_count)
    else:
        observations = simulate_earthquake(site_id=site_id, step_count=step_count)

    if not observations:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Simulator produced zero observations.",
        )

    t0 = observations[0].timestamp
    t1 = observations[-1].timestamp

    result = _pipeline.run(
        observations=observations,
        baselines=[],
        site_id=site_id,
        start_time=t0,
        end_time=t1,
        disaster_type=norm_disaster,
    )
    set_latest_result(result)
    return result

