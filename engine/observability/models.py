"""Data models for PRE-SHIELD Observability, Audit & Run Trace Foundation.

Phase 9: Prototype Observability, Audit & Run Trace Foundation.
Pure software-only observability layer providing structured audit events
and run execution traces for the PRE-SHIELD analytical pipeline.

Architectural Rules:
- Immutable frozen models with extra="forbid".
- Pure analytical observability with zero database writes or external network calls.
- Does NOT contain risk_score, flood_probability, emergency_order, or new intelligence.
- Strictly sanitized: no secrets, credentials, or arbitrary payloads stored.
"""

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4
from pydantic import BaseModel, ConfigDict, Field


class AuditStatus(str, Enum):
    """Execution lifecycle status for audit events and pipeline runs."""

    STARTED = "STARTED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


class PipelineStage(str, Enum):
    """Deterministic topological stages of the PRE-SHIELD analytical pipeline."""

    INPUT = "INPUT"
    QUALITY = "QUALITY"
    BASELINE = "BASELINE"
    ANOMALY = "ANOMALY"
    FEATURES = "FEATURES"
    EVIDENCE = "EVIDENCE"
    STATE = "STATE"
    RAI = "RAI"
    AWE = "AWE"
    EXPLANATION = "EXPLANATION"
    ALERT = "ALERT"
    LEARNING = "LEARNING"
    OUTPUT = "OUTPUT"


class AuditEvent(BaseModel):
    """Immutable audit record for a single stage execution in the pipeline.

    Captures lifecycle status, timing, input/output counts, error diagnostics,
    and safe metadata without storing canonical payloads or sensitive credentials.
    """

    event_id: UUID = Field(
        default_factory=uuid4,
        description="Unique identifier for this specific stage audit event.",
    )
    run_id: UUID = Field(
        ...,
        description="Correlation identifier matching the overarching pipeline run.",
    )
    disaster_type: str = Field(
        default="FLOOD",
        description="Hazard disaster type for this execution stage.",
    )
    stage: PipelineStage = Field(
        ...,
        description="Pipeline stage to which this audit event belongs.",
    )
    status: AuditStatus = Field(
        ...,
        description="Lifecycle status of this stage execution.",
    )
    started_at: datetime = Field(
        ...,
        description="Timestamp when the stage execution started (UTC).",
    )
    completed_at: datetime | None = Field(
        default=None,
        description="Timestamp when the stage execution completed or terminated (UTC).",
    )
    duration_ms: float | None = Field(
        default=None,
        description="Calculated execution duration in milliseconds.",
    )
    message: str | None = Field(
        default=None,
        description="Descriptive status note or reason (e.g., skip justification).",
    )
    input_count: int | None = Field(
        default=None,
        description="Number of items or records supplied as input to this stage.",
    )
    output_count: int | None = Field(
        default=None,
        description="Number of items or records produced as output by this stage.",
    )
    error_type: str | None = Field(
        default=None,
        description="Exception or error class name if the stage failed.",
    )
    error_message: str | None = Field(
        default=None,
        description="Safe diagnostic error summary free of credentials.",
    )
    metadata: dict[str, str] = Field(
        default_factory=dict,
        description="Safe, sanitized contextual metadata key-value pairs.",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Creation timestamp of this audit event record (UTC).",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )


class PipelineRunTrace(BaseModel):
    """Immutable execution trace aggregating all stage audit events for a pipeline run.

    Provides complete auditability of what the pipeline produced and which stages
    completed, failed, or were skipped without fabricating intelligence metrics.
    """

    run_id: UUID = Field(
        ...,
        description="Unique execution run identifier.",
    )
    site_id: str = Field(
        ...,
        min_length=1,
        description="Monitoring site code evaluated during this run.",
    )
    disaster_type: str = Field(
        default="FLOOD",
        description="Hazard disaster profile evaluated during this pipeline run.",
    )
    started_at: datetime = Field(
        ...,
        description="Timestamp when the pipeline execution started (UTC).",
    )
    completed_at: datetime | None = Field(
        default=None,
        description="Timestamp when the pipeline execution concluded (UTC).",
    )
    status: AuditStatus = Field(
        ...,
        description="Overall execution status of the pipeline run.",
    )
    stage_events: list[AuditEvent] = Field(
        default_factory=list,
        description="Ordered sequence of stage audit events recorded during execution.",
    )
    completed_stage_count: int = Field(
        default=0,
        ge=0,
        description="Count of stages that finished with AuditStatus.COMPLETED.",
    )
    failed_stage_count: int = Field(
        default=0,
        ge=0,
        description="Count of stages that finished with AuditStatus.FAILED.",
    )
    skipped_stage_count: int = Field(
        default=0,
        ge=0,
        description="Count of stages that finished with AuditStatus.SKIPPED.",
    )
    total_stage_count: int = Field(
        default=0,
        ge=0,
        description="Total number of stages recorded in this run trace.",
    )
    duration_ms: float | None = Field(
        default=None,
        description="Total elapsed pipeline execution duration in milliseconds.",
    )
    error_count: int = Field(
        default=0,
        ge=0,
        description="Total count of recorded stage errors.",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Creation timestamp of this run trace record (UTC).",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )
