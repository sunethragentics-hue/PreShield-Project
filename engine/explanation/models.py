"""Data models for Decision Explanation & Evidence Traceability.

Architectural Boundaries:
- Pure analytical explanation models summarizing already-computed pipeline results.
- Frozen Pydantic models with extra="forbid".
- Zero database persistence, alert dispatches, or emergency recommendations.
- Reuses canonical ParameterType and state StateLevel without recreating enums.
- Synthetic prototype explanations for software verification only.
"""

from datetime import datetime, timezone
from uuid import UUID, uuid4
from pydantic import BaseModel, ConfigDict, Field

from backend.app.models.observation import ParameterType
from engine.state.models import StateLevel

# Re-export / alias StateType for compatibility
StateType = StateLevel


class ExplanationFactor(BaseModel):
    """Machine-readable evidence factor explaining an aspect of the decision context."""

    factor: str = Field(
        ...,
        min_length=1,
        description="Machine-readable factor identifier (e.g., 'evidence_coverage', 'rainfall_trend').",
    )
    value: str = Field(
        ...,
        description="Observed analytical value or classification string.",
    )
    description: str = Field(
        ...,
        min_length=1,
        description="Human-readable explanation of this factor.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )


class EvidenceTrace(BaseModel):
    """Traceability context identifying observations and parameters contributing to an explanation."""

    observation_ids: list[UUID] = Field(
        default_factory=list,
        description="Explicit list of canonical observation UUIDs contributing to this evaluation.",
    )
    parameters: list[ParameterType] = Field(
        default_factory=list,
        description="List of canonical telemetry parameters evaluated in the supporting evidence.",
    )
    anomaly_count: int = Field(
        ...,
        ge=0,
        description="Count of anomalous valid observations supporting this evaluation.",
    )
    coverage_ratio: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Fraction of canonical hazard parameters available in the supporting evidence.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )


class DecisionExplanation(BaseModel):
    """Deterministic, structured analytical explanation for a PRE-SHIELD decision evaluation.

    Prototype Disclaimer:
    This model produces a descriptive software explanation of synthetic analytical outputs.
    It does NOT constitute a real-world flood warning, emergency instruction,
    evacuation recommendation, or disaster decision.
    """

    explanation_id: UUID = Field(
        default_factory=uuid4,
        description="Unique identifier for this decision explanation record.",
    )
    site_id: str = Field(
        ...,
        min_length=1,
        description="Monitoring site code.",
    )
    disaster_type: str = Field(
        default="FLOOD",
        description="Disaster type evaluated (FLOOD, LANDSLIDE, EARTHQUAKE).",
    )
    timestamp: datetime = Field(
        ...,
        description="UTC timestamp of the evaluated observation/evidence context.",
    )
    state: StateLevel = Field(
        ...,
        description="Hazard state level evaluated by the Phase 4C state machine.",
    )
    previous_state: StateLevel | None = Field(
        default=None,
        description="Previous state level prior to this assessment, or None if initial evaluation.",
    )
    state_changed: bool = Field(
        ...,
        description="True if state transitioned from previous_state, or True for initial assessment.",
    )
    evidence_coverage: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Fraction of canonical parameters available in the supporting evidence snapshot.",
    )
    anomaly_count: int = Field(
        ...,
        ge=0,
        description="Total anomalous valid observations across all available parameters.",
    )
    anomalous_parameters: list[ParameterType] = Field(
        default_factory=list,
        description="Parameters exhibiting anomalous behavior in the supporting evidence.",
    )
    rising_parameters: list[ParameterType] = Field(
        default_factory=list,
        description="Parameters exhibiting a RISING temporal trend in the supporting evidence.",
    )
    falling_parameters: list[ParameterType] = Field(
        default_factory=list,
        description="Parameters exhibiting a FALLING temporal trend in the supporting evidence.",
    )
    stable_parameters: list[ParameterType] = Field(
        default_factory=list,
        description="Parameters exhibiting a STABLE temporal trend in the supporting evidence.",
    )
    rai_score: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Supporting synthetic RAI score, or None if RAI was not evaluated.",
    )
    rai_confidence: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Supporting synthetic RAI confidence indicator, or None if RAI was not evaluated.",
    )
    awe_status: str | None = Field(
        default=None,
        description="Supporting synthetic AWE status, or None if AWE was not evaluated.",
    )
    awe_estimated_minutes: float | None = Field(
        default=None,
        ge=0.0,
        description="Supporting synthetic AWE estimated window duration in minutes, or None if not applicable.",
    )
    primary_rationale: str = Field(
        ...,
        description="Human-readable primary analytical rationale explaining this decision.",
    )
    factors: list[ExplanationFactor] = Field(
        default_factory=list,
        description="List of machine-readable evidence factors.",
    )
    trace: EvidenceTrace = Field(
        ...,
        description="Traceability context linking back to contributing observations and parameters.",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when this explanation was assembled.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )
