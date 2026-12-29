"""Data models for PRE-SHIELD execution history and audit trail.

Architectural Rules:
- Pure analytical summary models extracted from PipelineResult.
- Frozen Pydantic models with extra="forbid".
- ZERO new risk scoring, state transitions, anomaly scores, or analytical logic.
- All values copied directly from existing pipeline outputs.
"""

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from engine.state.models import StateLevel


class ExecutionStatus(str, Enum):
    """Lifecycle status of a pipeline execution record."""

    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"


class ExecutionRecord(BaseModel):
    """Immutable audit record summarizing a single PREShieldPipeline execution.

    Extracts and preserves descriptive information from an existing PipelineResult
    without introducing new analytical calculations.

    Prototype Disclaimer:
    This record summarizes outputs from synthetic analytical components. It does NOT
    constitute a real-world flood prediction, emergency warning, or disaster record.
    """

    execution_id: UUID = Field(
        default_factory=uuid4,
        description="Unique identifier for this execution audit record.",
    )
    site_id: str = Field(
        ...,
        min_length=1,
        description="Monitoring site code evaluated in this execution.",
    )
    started_at: datetime = Field(
        ...,
        description="UTC timestamp when pipeline execution began.",
    )
    completed_at: datetime | None = Field(
        default=None,
        description="UTC timestamp when pipeline execution completed, or None if still running.",
    )
    status: ExecutionStatus = Field(
        ...,
        description="Lifecycle status of this execution.",
    )
    input_observation_count: int = Field(
        ...,
        ge=0,
        description="Total canonical observations submitted as pipeline input.",
    )
    valid_observation_count: int = Field(
        ...,
        ge=0,
        description="Observations evaluated as QualityStatus.VALID.",
    )
    degraded_observation_count: int = Field(
        ...,
        ge=0,
        description="Observations evaluated as QualityStatus.DEGRADED.",
    )
    invalid_observation_count: int = Field(
        ...,
        ge=0,
        description="Observations evaluated as QualityStatus.INVALID.",
    )
    state: StateLevel | None = Field(
        default=None,
        description="Evaluated hazard state level (S0-S5), or None if evaluation failed.",
    )
    previous_state: StateLevel | None = Field(
        default=None,
        description="Previous hazard state level provided as context, or None.",
    )
    state_changed: bool = Field(
        default=False,
        description="Whether the evaluated state differs from the previous state.",
    )
    alert_severity: str | None = Field(
        default=None,
        description="Severity level of the alert event generated, or None.",
    )
    alert_status: str | None = Field(
        default=None,
        description="Status of the alert event generated (CREATED/SUPPRESSED), or None.",
    )
    anomaly_count: int = Field(
        default=0,
        ge=0,
        description="Total observations classified as ANOMALOUS in this execution.",
    )
    evidence_coverage: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Fraction of canonical hazard parameters with valid evidence.",
    )
    rai_score: float | None = Field(
        default=None,
        description="Synthetic RAI score from this execution, or None.",
    )
    rai_confidence: float | None = Field(
        default=None,
        description="Synthetic RAI confidence indicator from this execution, or None.",
    )
    awe_status: str | None = Field(
        default=None,
        description="Synthetic AWE status from this execution, or None.",
    )
    awe_estimated_minutes: float | None = Field(
        default=None,
        description="Synthetic AWE estimated window in minutes, or None.",
    )
    explanation_id: UUID | None = Field(
        default=None,
        description="Linked DecisionExplanation UUID for cross-record traceability, or None.",
    )
    alert_event_id: UUID | None = Field(
        default=None,
        description="Linked AlertEvent UUID for cross-record traceability, or None.",
    )
    learning_proposal_count: int = Field(
        default=0,
        ge=0,
        description="Number of baseline learning proposals generated in this execution.",
    )
    processing_duration_ms: float | None = Field(
        default=None,
        ge=0.0,
        description="Approximate pipeline processing duration in milliseconds, or None.",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when this audit record was created.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )
