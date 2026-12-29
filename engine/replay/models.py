"""Data models for PRE-SHIELD Scenario Replay & End-to-End Validation.

Phase 10: Prototype Validation, Scenario Replay & End-to-End Demonstration Layer.
Defines immutable models for scenario types, scenario observation specs,
replay steps, and execution results.

Architectural Rules:
- Frozen Pydantic models with extra="forbid".
- Pure analytical models with zero database persistence or external network calls.
- Canonical Observation contract remains byte-for-byte unchanged; ScenarioObservation
  acts strictly as a scenario-specification helper that produces canonical Observations.
- Replay results contain zero risk scores, flood probabilities, or emergency commands.
"""

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4
from pydantic import BaseModel, ConfigDict, Field

from backend.app.models.observation import Observation, ParameterType
from engine.state.models import StateLevel


class ScenarioType(str, Enum):
    """Supported deterministic synthetic evaluation scenario types."""

    NORMAL = "NORMAL"
    ESCALATING = "ESCALATING"
    RECOVERING = "RECOVERING"
    SENSOR_DEGRADED = "SENSOR_DEGRADED"
    SENSOR_MISSING = "SENSOR_MISSING"
    # Multi-disaster scenarios (Phase 11 multi-hazard extension)
    LS_ESCALATING = "LS_ESCALATING"
    LS_RECOVERING = "LS_RECOVERING"
    EQ_ESCALATING = "EQ_ESCALATING"
    EQ_RECOVERING = "EQ_RECOVERING"


class ScenarioObservation(BaseModel):
    """Specification model for generating synthetic observation telemetry.

    Does NOT replace the canonical Observation model. Serves as a specification
    that converts cleanly into canonical Observation instances.
    """

    observation_id: UUID = Field(
        default_factory=uuid4,
        description="Unique identifier for the synthetic observation specification.",
    )
    site_id: str = Field(
        ...,
        min_length=1,
        description="Target monitoring site code.",
    )
    parameter: ParameterType = Field(
        ...,
        description="Physical hazard parameter monitored.",
    )
    timestamp: datetime = Field(
        ...,
        description="UTC timestamp of the observation.",
    )
    value: float = Field(
        ...,
        description="Measurement value.",
    )
    unit: str = Field(
        ...,
        min_length=1,
        description="Engineering measurement unit.",
    )
    quality: str = Field(
        default="VALID",
        description="Intended technical quality category ('VALID', 'DEGRADED', 'INVALID').",
    )
    source_type: str = Field(
        default="scenario_replay",
        description="Source identifier indicating synthetic generation.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )

    def to_observation(self) -> Observation:
        """Convert this scenario specification into a canonical Observation instance.

        Returns:
            Canonical Observation adhering strictly to backend.app.models.observation.
        """
        qual_upper = self.quality.upper()
        if qual_upper == "DEGRADED":
            quality_score = 0.50
        elif qual_upper == "INVALID":
            quality_score = 0.0
        else:
            quality_score = 1.0

        return Observation(
            observation_id=self.observation_id,
            timestamp=self.timestamp,
            site_id=self.site_id,
            source_id=self.source_type,
            sensor_id=f"sensor_{self.parameter.value}",
            parameter=self.parameter,
            value=self.value,
            unit=self.unit,
            quality_score=quality_score,
            reliability_score=1.0,
        )


class ReplayStep(BaseModel):
    """A discrete temporal step within a scenario replay sequence.

    Contains the exact canonical observations dispatched for that step's evaluation
    window along with optional expected hazard state assertions.
    """

    step_number: int = Field(
        ...,
        ge=1,
        description="1-indexed sequence number of this replay step.",
    )
    timestamp: datetime = Field(
        ...,
        description="Evaluation window end timestamp for this step (UTC).",
    )
    observations: list[Observation] = Field(
        default_factory=list,
        description="Canonical Observation records supplied to the pipeline for this step.",
    )
    expected_state: StateLevel | None = Field(
        default=None,
        description="Optional expected hazard state level (S0-S5) for deterministic validation.",
    )
    description: str = Field(
        ...,
        description="Human-readable explanation of this step's synthetic conditions.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )


class ReplayResult(BaseModel):
    """Aggregated, deterministic validation record of a complete scenario replay.

    Captures the end-to-end execution trajectory, observed state sequence,
    run/trace correlations, alert/learning counts, and validation status.
    """

    replay_id: UUID = Field(
        default_factory=uuid4,
        description="Unique identifier for this scenario replay run.",
    )
    scenario_type: ScenarioType = Field(
        ...,
        description="Category of synthetic scenario evaluated.",
    )
    site_id: str = Field(
        ...,
        min_length=1,
        description="Evaluated monitoring site code.",
    )
    total_steps: int = Field(
        ...,
        ge=0,
        description="Total number of replay steps defined in the scenario.",
    )
    successful_steps: int = Field(
        ...,
        ge=0,
        description="Count of steps that completed pipeline execution successfully.",
    )
    failed_steps: int = Field(
        ...,
        ge=0,
        description="Count of steps that encountered fatal pipeline failures.",
    )
    states_observed: list[str] = Field(
        default_factory=list,
        description="Sequential list of hazard state levels evaluated across steps.",
    )
    final_state: str | None = Field(
        default=None,
        description="Final hazard state level reached at the conclusion of the replay.",
    )
    run_ids: list[str] = Field(
        default_factory=list,
        description="Collection of Phase 8/9 pipeline run_ids generated for each step.",
    )
    trace_ids: list[str] = Field(
        default_factory=list,
        description="Collection of Phase 9 PipelineRunTrace correlation IDs.",
    )
    alerts_triggered: int = Field(
        default=0,
        ge=0,
        description="Total count of AlertEvents generated across all replay steps.",
    )
    alerts_generated: int = Field(
        default=0,
        ge=0,
        description="Alias for alerts_triggered matching Phase 8 terminology.",
    )
    learning_proposals_generated: int = Field(
        default=0,
        ge=0,
        description="Total count of BaselineUpdateProposals generated across all steps.",
    )
    duration_ms: float = Field(
        default=0.0,
        ge=0.0,
        description="Total elapsed replay execution duration in milliseconds.",
    )
    overall_status: str = Field(
        default="COMPLETED",
        description="Overall execution status of the replay (e.g., 'COMPLETED', 'FAILED').",
    )
    validation_passed: bool = Field(
        ...,
        description="True if all step expectations and state trajectory checks passed.",
    )
    validation_errors: list[str] = Field(
        default_factory=list,
        description="List of validation error messages if validation failed.",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp when this replay result was compiled (UTC).",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )
