"""API endpoints for executing the full PRE-SHIELD analytical orchestration pipeline.

Phase 8 adds POST /api/v1/pipeline/evaluate with strict PipelineEvaluateRequest schema.
The original POST /api/v1/pipeline/run endpoint is preserved for backward compatibility.
"""

from datetime import datetime
from fastapi import APIRouter, status
from pydantic import BaseModel, ConfigDict, Field

from backend.app.models.observation import Observation
from engine.baseline.models import BaselineProfile
from engine.pipeline.models import PipelineResult
from engine.pipeline.orchestrator import PREShieldPipeline
from engine.state.models import StateLevel

router = APIRouter()


class PipelineRunRequest(BaseModel):
    """Payload for executing the end-to-end PRE-SHIELD analytical pipeline (legacy /run)."""

    site_id: str = Field(
        ...,
        min_length=1,
        description="Monitoring site identifier.",
    )
    observations: list[Observation] = Field(
        ...,
        description="Collection of Canonical Observation records for the evaluation window.",
    )
    baselines: list[BaselineProfile] = Field(
        default_factory=list,
        description="Historical baseline profiles for matching against observations.",
    )
    start_time: datetime = Field(
        ...,
        description="Start timestamp of the observation evaluation window (UTC).",
    )
    end_time: datetime = Field(
        ...,
        description="End timestamp of the observation evaluation window (UTC).",
    )
    previous_state: StateLevel | str | None = Field(
        default=None,
        description="Optional previous hazard state level (S0-S5) for transition validation.",
    )

    model_config = ConfigDict(extra="forbid")


class PipelineEvaluateRequest(BaseModel):
    """Strict Pydantic request schema for POST /api/v1/pipeline/evaluate.

    Phase 8 canonical evaluation endpoint. All fields are strictly validated
    with extra='forbid'. No analytical calculations are performed here.
    """

    site_id: str = Field(
        ...,
        min_length=1,
        description="Monitoring site identifier.",
    )
    observations: list[Observation] = Field(
        ...,
        min_length=1,
        description="Non-empty collection of Canonical Observations for the evaluation window.",
    )
    baselines: list[BaselineProfile] = Field(
        default_factory=list,
        description="Historical baseline profiles for matching (site_id, parameter) pairs.",
    )
    start_time: datetime = Field(
        ...,
        description="Start timestamp of the observation evaluation window (UTC).",
    )
    end_time: datetime = Field(
        ...,
        description="End timestamp of the observation evaluation window (UTC).",
    )
    previous_state: StateLevel | str | None = Field(
        default=None,
        description="Optional previous hazard state level (S0-S5) for transition validation.",
    )

    model_config = ConfigDict(extra="forbid")


_latest_pipeline_result: PipelineResult | None = None


def get_latest_result() -> PipelineResult | None:
    """Return the cached latest pipeline result."""
    return _latest_pipeline_result


def set_latest_result(result: PipelineResult) -> None:
    """Update the cached latest pipeline result."""
    global _latest_pipeline_result
    _latest_pipeline_result = result


@router.get(
    "/latest",
    response_model=PipelineResult,
    status_code=status.HTTP_200_OK,
    summary="Get Latest Pipeline Result",
    description="Retrieve the most recent pipeline execution result or an initial baseline evaluation.",
)
def get_latest_pipeline() -> PipelineResult:
    """Retrieve the latest pipeline execution result, generating an initial default if none exists."""
    global _latest_pipeline_result
    if _latest_pipeline_result is None:
        from engine.replay.scenarios import ScenarioFactory, ScenarioType, create_default_baselines
        steps = ScenarioFactory.create_scenario(ScenarioType.NORMAL, "site-01")
        if steps:
            s0 = steps[0]
            pipeline = PREShieldPipeline()
            _latest_pipeline_result = pipeline.run(
                observations=s0.observations,
                baselines=create_default_baselines("site-01"),
                site_id="site-01",
                start_time=min(o.timestamp for o in s0.observations),
                end_time=s0.timestamp,
            )
    return _latest_pipeline_result


@router.post(
    "/run",
    response_model=PipelineResult,
    status_code=status.HTTP_200_OK,
    summary="Execute Analytical Orchestration Pipeline (legacy)",
    description=(
        "Executes the full PRE-SHIELD analytical pipeline (Quality -> Baselines -> "
        "Anomalies -> Features -> Evidence -> State -> RAI -> AWE -> Explanation -> "
        "Alert -> Learning). "
        "Operates statelessly with zero database persistence and zero external alerts."
    ),
)
def run_pipeline(request: PipelineRunRequest) -> PipelineResult:
    """Execute the end-to-end analytical pipeline with zero database persistence."""
    pipeline = PREShieldPipeline()
    result = pipeline.run(
        observations=request.observations,
        baselines=request.baselines,
        site_id=request.site_id,
        start_time=request.start_time,
        end_time=request.end_time,
        previous_state=request.previous_state,
    )
    set_latest_result(result)
    return result


@router.post(
    "/evaluate",
    response_model=PipelineResult,
    status_code=status.HTTP_200_OK,
    summary="Evaluate Analytical Pipeline (Phase 8)",
    description=(
        "Phase 8 canonical evaluation endpoint. Executes the full PRE-SHIELD analytical "
        "pipeline including alert orchestration and controlled learning proposals. "
        "Operates statelessly with zero database persistence, zero external notifications, "
        "and zero real-world emergency actions. "
        "Phase 8 coordinates synthetic analytical components for software validation. "
        "It does not constitute real-world flood prediction, emergency warning, "
        "evacuation authorization, disaster-response decision-making, or public "
        "emergency broadcasting."
    ),
)
def evaluate_pipeline(request: PipelineEvaluateRequest) -> PipelineResult:
    """Execute the Phase 8 end-to-end analytical pipeline including alert and learning stages."""
    pipeline = PREShieldPipeline()
    result = pipeline.run(
        observations=request.observations,
        baselines=request.baselines,
        site_id=request.site_id,
        start_time=request.start_time,
        end_time=request.end_time,
        previous_state=request.previous_state,
    )
    set_latest_result(result)
    return result
