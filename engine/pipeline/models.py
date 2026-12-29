"""Data models for PRE-SHIELD Analytical Pipeline Orchestration.

Architectural Boundaries:
- Pure analytical pipeline result models aggregating outputs across all stages.
- Frozen Pydantic models with extra="forbid".
- Zero database persistence, external network calls, alerts, or emergency actions.
- Source-agnostic execution models.
"""

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4
from pydantic import BaseModel, ConfigDict, Field

from engine.alerts.models import AlertEvent
from engine.anomaly.models import AnomalyAssessment
from engine.decision.models import AWEAssessment, RAIAssessment
from engine.disaster.evidence import DisasterEvidenceSnapshot
from engine.disaster.models import DisasterType
from engine.disaster.state import DisasterStateAssessment
from engine.explanation.models import DecisionExplanation
from engine.features.evidence import EvidenceSnapshot
from engine.learning.models import BaselineUpdateProposal
from engine.observability.models import PipelineRunTrace
from engine.quality.models import QualityAssessment
from engine.state.models import StateAssessment


class PipelineStatus(str, Enum):
    """Execution status for the analytical orchestration pipeline."""

    COMPLETE = "COMPLETE"   # Phase 8 canonical success status
    SUCCESS = "COMPLETE"    # Backward-compatible alias (maps to COMPLETE)
    PARTIAL = "PARTIAL"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    FAILED = "FAILED"


class PipelineInput(BaseModel):
    """Validated input bundle for the PRE-SHIELD analytical pipeline.

    Contains all data required to run one full pipeline evaluation.
    """

    site_id: str = Field(
        ...,
        min_length=1,
        description="Monitoring site identifier.",
    )
    disaster_type: DisasterType = Field(
        default=DisasterType.FLOOD,
        description="Hazard disaster type evaluated (FLOOD, LANDSLIDE, EARTHQUAKE).",
    )
    observations: list = Field(
        default_factory=list,
        description="Canonical Observation instances to evaluate.",
    )
    baselines: list = Field(
        default_factory=list,
        description="Historical BaselineProfile instances for matching.",
    )
    start_time: datetime = Field(
        ...,
        description="Evaluation window start timestamp (UTC).",
    )
    end_time: datetime = Field(
        ...,
        description="Evaluation window end timestamp (UTC).",
    )
    previous_state: str | None = Field(
        default=None,
        description="Optional previous hazard state level (S0-S5) for transition validation.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )


class ProcessingSummary(BaseModel):
    """Compact human-readable summary of a pipeline execution run."""

    pipeline_id: UUID = Field(..., description="Pipeline run identifier.")
    site_id: str = Field(..., description="Evaluated monitoring site.")
    disaster_type: str = Field(default="FLOOD", description="Evaluated disaster type.")
    status: PipelineStatus = Field(..., description="Overall pipeline status.")
    observation_count: int = Field(..., ge=0, description="Total observations submitted.")
    valid_observation_count: int = Field(..., ge=0, description="VALID observations count.")
    state_level: str | None = Field(default=None, description="Evaluated state level (S0-S5).")
    alert_severity: str | None = Field(default=None, description="Alert severity if alert was generated.")
    learning_proposal_count: int = Field(
        default=0, ge=0, description="Number of learning proposals generated."
    )
    error_count: int = Field(default=0, ge=0, description="Number of pipeline error messages.")

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )


class PipelineResult(BaseModel):
    """Aggregated, deterministic result produced by the PRE-SHIELD analytical pipeline.

    Phase 8 adds alert orchestration and learning proposal integration to the existing
    Phase 5 orchestration result.

    Prototype Disclaimer:
    This result aggregates synthetic analytical stages for software validation. It does
    NOT constitute real-world flood prediction, emergency decision-making, evacuation
    orders, or disaster alerting.
    """

    pipeline_id: UUID = Field(
        default_factory=uuid4,
        description="Unique identifier for this pipeline execution run.",
    )
    site_id: str = Field(
        ...,
        min_length=1,
        description="Monitoring site code evaluated by the pipeline.",
    )
    disaster_type: DisasterType = Field(
        default=DisasterType.FLOOD,
        description="Disaster type evaluated during this pipeline run.",
    )
    timestamp: datetime = Field(
        ...,
        description="Evaluation timestamp representing the end of the telemetry window.",
    )
    status: PipelineStatus = Field(
        ...,
        description="Overall execution status of the pipeline run.",
    )
    observation_count: int = Field(
        ...,
        ge=0,
        description="Total raw observations supplied for evaluation.",
    )
    valid_observation_count: int = Field(
        ...,
        ge=0,
        description="Count of observations evaluated as QualityStatus.VALID.",
    )
    quality_assessments: list[QualityAssessment] = Field(
        default_factory=list,
        description="Quality assessments for every submitted observation, preserving VALID/DEGRADED/INVALID results.",
    )
    anomaly_assessments: list[AnomalyAssessment] = Field(
        default_factory=list,
        description="List of anomaly assessments generated across evaluated observations.",
    )
    evidence_snapshot: EvidenceSnapshot | None = Field(
        default=None,
        description="Integrated multi-sensor evidence snapshot, or None if evaluation failed.",
    )
    disaster_evidence: DisasterEvidenceSnapshot | None = Field(
        default=None,
        description="Disaster-specific multi-sensor evidence snapshot.",
    )
    state_assessment: StateAssessment | None = Field(
        default=None,
        description="Evaluated hazard state assessment (S0-S5), or None if evaluation failed.",
    )
    disaster_state: DisasterStateAssessment | None = Field(
        default=None,
        description="Evaluated disaster-specific synthetic hazard state assessment.",
    )
    rai_assessment: RAIAssessment | None = Field(
        default=None,
        description="Evaluated synthetic prototype RAI assessment, or None if evaluation failed.",
    )
    awe_assessment: AWEAssessment | None = Field(
        default=None,
        description="Evaluated synthetic prototype AWE assessment, or None if evaluation failed.",
    )
    explanation: DecisionExplanation | None = Field(
        default=None,
        description="Structured decision explanation with evidence traceability, or None if failed.",
    )
    alert_event: AlertEvent | None = Field(
        default=None,
        description="Structured alert event generated by the alert engine, or None if skipped.",
    )
    learning_proposals: list[BaselineUpdateProposal] = Field(
        default_factory=list,
        description="Baseline update proposals generated by the learning engine for eligible observations.",
    )
    processing_summary: ProcessingSummary | None = Field(
        default=None,
        description="Compact human-readable summary of the pipeline execution.",
    )
    errors: list[str] = Field(
        default_factory=list,
        description="List of non-fatal warnings or fatal pipeline error messages.",
    )
    completed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when the pipeline execution completed.",
    )
    run_id: UUID | None = Field(
        default=None,
        description="Unique execution run identifier matching the observability trace (Phase 9).",
    )
    trace: PipelineRunTrace | None = Field(
        default=None,
        description="Software execution trace and stage audit record (Phase 9).",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )
