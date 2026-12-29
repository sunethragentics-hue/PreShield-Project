"""API response schemas for execution history endpoints.

Architectural Rules:
- Read-only Pydantic response models for the REST API layer.
- Mirrors ExecutionRecord fields with optional JSON-friendly names.
- No new analytical calculations.
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from engine.execution.models import ExecutionStatus
from engine.state.models import StateLevel


class ExecutionRecordResponse(BaseModel):
    """JSON-serializable representation of a single ExecutionRecord for API responses."""

    execution_id: UUID
    site_id: str
    started_at: datetime
    completed_at: datetime | None = None
    status: ExecutionStatus
    input_observation_count: int
    valid_observation_count: int
    degraded_observation_count: int
    invalid_observation_count: int
    state: StateLevel | None = None
    previous_state: StateLevel | None = None
    state_changed: bool
    alert_severity: str | None = None
    alert_status: str | None = None
    anomaly_count: int
    evidence_coverage: float
    rai_score: float | None = None
    rai_confidence: float | None = None
    awe_status: str | None = None
    awe_estimated_minutes: float | None = None
    explanation_id: UUID | None = None
    alert_event_id: UUID | None = None
    learning_proposal_count: int
    processing_duration_ms: float | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ExecutionListResponse(BaseModel):
    """Paginated list of execution records."""

    total: int = Field(..., ge=0, description="Total matching execution records.")
    records: list[ExecutionRecordResponse] = Field(
        default_factory=list,
        description="Execution records ordered newest-first.",
    )

    model_config = ConfigDict(from_attributes=True)
