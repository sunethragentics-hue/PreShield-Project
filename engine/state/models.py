"""Data models for hazard state levels and state classification assessments."""

from datetime import datetime, timezone
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field
from backend.app.models.observation import ParameterType


class StateLevel(str, Enum):
    """Deterministic hazard state levels (S0 to S5).

    Architectural Boundary:
    These levels represent deterministic statistical and multi-sensor evidence states.
    They are synthetic prototype classifications, NOT real-world emergency categories,
    disaster declarations, or flood risk probabilities.
    """

    S0 = "S0"
    S1 = "S1"
    S2 = "S2"
    S3 = "S3"
    S4 = "S4"
    S5 = "S5"


class StateAssessment(BaseModel):
    """Deterministic assessment of a site's hazard state and decision context.

    Architectural Rules:
    - Pure computational result; decoupled from database persistence and notifications.
    - Captures evidence coverage, anomaly metrics, and supporting analytical rationale.
    - Zero risk scores, probabilities, alert levels, action windows, RAI, or AWE fields.
    """

    site_id: str = Field(..., min_length=1, description="Monitoring site code.")
    timestamp: datetime = Field(..., description="UTC timestamp of the evaluated observation/evidence snapshot.")
    state: StateLevel = Field(..., description="Evaluated hazard state level (S0-S5).")
    previous_state: StateLevel | None = Field(
        default=None,
        description="Previous state level prior to this assessment, or None if initial classification.",
    )
    state_changed: bool = Field(
        ...,
        description="True if the state transitioned from previous_state, or True for initial assessment.",
    )
    evidence_coverage: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Fraction of canonical hazard parameters available in the supporting evidence snapshot.",
    )
    anomaly_count: int = Field(
        ...,
        ge=0,
        description="Total anomalous valid observations across all parameters supporting this assessment.",
    )
    anomalous_parameters: list[ParameterType] = Field(
        default_factory=list,
        description="List of parameters exhibiting anomalous behavior in canonical order.",
    )
    supporting_reasons: list[str] = Field(
        default_factory=list,
        description="Deterministic analytical rationale explaining why this state was assigned.",
    )
    evaluated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when this state assessment was evaluated.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )
