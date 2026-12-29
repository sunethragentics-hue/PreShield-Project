"""API endpoints for PRE-SHIELD Prototype Validation and Scenario Replay.

Phase 10: Prototype Validation, Scenario Replay & End-to-End Demonstration Layer.
Provides endpoints to trigger deterministic scenario replays and list available
synthetic scenario templates without database writes or external network calls.

Architectural Rules:
- Pure software-only execution in memory.
- Zero database writes or external service calls.
- Strict Pydantic models with extra="forbid".
- Returns structured ReplayResult records.
"""

from datetime import datetime
from fastapi import APIRouter, status
from pydantic import BaseModel, ConfigDict, Field

from engine.replay.models import ReplayResult, ScenarioType
from engine.replay.runner import ScenarioReplayRunner

router = APIRouter()


class ReplayRunRequest(BaseModel):
    """Request payload for executing a deterministic scenario replay."""

    scenario_type: ScenarioType = Field(
        ...,
        description="Category of synthetic scenario to execute.",
    )
    site_id: str = Field(
        default="site-01",
        min_length=1,
        description="Monitoring site code evaluated during the replay.",
    )
    start_time: datetime | None = Field(
        default=None,
        description="Optional base timestamp for the scenario timeline (UTC).",
    )

    model_config = ConfigDict(extra="forbid")


class ScenarioInfo(BaseModel):
    """Metadata describing an available synthetic scenario template."""

    scenario_type: ScenarioType = Field(
        ...,
        description="Scenario type identifier.",
    )
    name: str = Field(
        ...,
        description="Display name of the scenario.",
    )
    description: str = Field(
        ...,
        description="Detailed description of the synthetic telemetry conditions.",
    )
    step_count: int = Field(
        ...,
        ge=1,
        description="Number of discrete temporal steps evaluated in this scenario.",
    )
    expected_trajectory: list[str] = Field(
        ...,
        description="Expected hazard state progression across steps.",
    )

    model_config = ConfigDict(extra="forbid")


SCENARIO_CATALOG: list[ScenarioInfo] = [
    ScenarioInfo(
        scenario_type=ScenarioType.NORMAL,
        name="Normal Baseline Operation",
        description="Stable baseline telemetry across 3 steps exhibiting non-anomalous behavior.",
        step_count=3,
        expected_trajectory=["S0", "S0", "S0"],
    ),
    ScenarioInfo(
        scenario_type=ScenarioType.ESCALATING,
        name="Controlled State Escalation",
        description="Multi-sensor worsening across 5 steps demonstrating single-step escalation S1 -> S2 -> S3 -> S4 -> S5.",
        step_count=5,
        expected_trajectory=["S1", "S2", "S3", "S4", "S5"],
    ),
    ScenarioInfo(
        scenario_type=ScenarioType.RECOVERING,
        name="Controlled State Recovery",
        description="Telemetry receding across 3 steps demonstrating single-step de-escalation S2 -> S1 -> S0.",
        step_count=3,
        expected_trajectory=["S2", "S1", "S0"],
    ),
    ScenarioInfo(
        scenario_type=ScenarioType.SENSOR_DEGRADED,
        name="Sensor Quality Degradation",
        description="Telemetry with degraded quality scores (0.50) demonstrating quality assessment and robust partial processing.",
        step_count=3,
        expected_trajectory=["S0", "S0", "S0"],
    ),
    ScenarioInfo(
        scenario_type=ScenarioType.SENSOR_MISSING,
        name="Missing Sensor Channel",
        description="Telemetry with omitted sensor channel (soil_moisture) demonstrating coverage ratio handling.",
        step_count=3,
        expected_trajectory=["S0", "S0", "S0"],
    ),
    ScenarioInfo(
        scenario_type=ScenarioType.LS_ESCALATING,
        name="Landslide Slope Instability Escalation",
        description="Geotechnical worsening across 5 steps demonstrating landslide state escalation S1 -> S2 -> S3 -> S4 -> S5.",
        step_count=5,
        expected_trajectory=["S1", "S2", "S3", "S4", "S5"],
    ),
    ScenarioInfo(
        scenario_type=ScenarioType.LS_RECOVERING,
        name="Landslide Slope Stabilization",
        description="Slope stability telemetry recovering across 3 steps demonstrating de-escalation S2 -> S1 -> S0.",
        step_count=3,
        expected_trajectory=["S2", "S1", "S0"],
    ),
    ScenarioInfo(
        scenario_type=ScenarioType.EQ_ESCALATING,
        name="Earthquake Seismic Motion Escalation",
        description="Seismic ground motion acceleration across 5 steps demonstrating earthquake state escalation S1 -> S2 -> S3 -> S4 -> S5.",
        step_count=5,
        expected_trajectory=["S1", "S2", "S3", "S4", "S5"],
    ),
    ScenarioInfo(
        scenario_type=ScenarioType.EQ_RECOVERING,
        name="Earthquake Post-Tremor Attenuation",
        description="Seismic telemetry stabilizing across 3 steps demonstrating de-escalation S2 -> S1 -> S0.",
        step_count=3,
        expected_trajectory=["S2", "S1", "S0"],
    ),
]


@router.post(
    "/run",
    response_model=ReplayResult,
    status_code=status.HTTP_200_OK,
    summary="Execute a deterministic scenario replay",
    description=(
        "Executes a synthetic multi-step scenario through the full PRE-SHIELD "
        "pipeline (Phases 1-9) in-memory and returns structured validation results."
    ),
)
def run_scenario(request: ReplayRunRequest) -> ReplayResult:
    """Execute a scenario replay in memory and return validation results."""
    runner = ScenarioReplayRunner()
    result = runner.run_scenario(
        scenario_type=request.scenario_type,
        site_id=request.site_id,
        start_time=request.start_time,
    )
    if runner.last_pipeline_result is not None:
        from backend.app.api.v1.endpoints.pipeline import set_latest_result
        set_latest_result(runner.last_pipeline_result)
    return result


@router.get(
    "/scenarios",
    response_model=list[ScenarioInfo],
    status_code=status.HTTP_200_OK,
    summary="List available scenario templates",
    description="Returns metadata describing all supported synthetic replay scenarios.",
)
def list_scenarios() -> list[ScenarioInfo]:
    """Return the catalog of available scenario replay templates."""
    return SCENARIO_CATALOG
