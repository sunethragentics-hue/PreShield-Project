"""Disaster-Specific Hazard State Assessment Foundation.

Defines the DisasterStateAssessment data contract aggregating evaluated
synthetic state levels (S0–S5) for Flood, Landslide, and Earthquake hazards.

Prototype Disclaimer:
S0–S5 are synthetic prototype software state-machine levels for algorithmic
demonstration and pipeline testing. They are NOT real-world disaster warnings,
emergency advisories, civil defense alert levels, or evacuation mandates.
"""

from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, Field

from backend.app.models.observation import ParameterType
from engine.disaster.models import DisasterType
from engine.state.models import StateLevel


class DisasterStateAssessment(BaseModel):
    """Deterministic assessment of a site's synthetic hazard state across disaster profiles.

    Architectural Rules:
    - Pure computational result; decoupled from database persistence and real emergency dispatch.
    - Captures evidence coverage, anomaly metrics, trends, and supporting analytical rationale.
    - Zero probability, risk score, hazard score, or predictive accuracy metrics.
    """

    disaster_type: DisasterType = Field(
        ...,
        description="Hazard disaster type evaluated (FLOOD, LANDSLIDE, EARTHQUAKE).",
    )
    site_id: str = Field(
        ...,
        min_length=1,
        description="Monitoring site code evaluated.",
    )
    timestamp: datetime = Field(
        ...,
        description="UTC timestamp of the evaluated observation/evidence snapshot.",
    )
    previous_state: StateLevel | None = Field(
        default=None,
        description="Previous state level (S0-S5) prior to this assessment, or None if initial evaluation.",
    )
    current_state: StateLevel = Field(
        ...,
        description="Evaluated synthetic prototype hazard state level (S0-S5).",
    )
    state_changed: bool = Field(
        ...,
        description="True if state transitioned from previous_state, or True for initial assessment.",
    )
    evidence_coverage: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Fraction of profile parameters available in supporting evidence.",
    )
    anomaly_count: int = Field(
        ...,
        ge=0,
        description="Total anomalous valid observations across all parameters supporting this assessment.",
    )
    anomalous_parameters: list[ParameterType] = Field(
        default_factory=list,
        description="Parameters exhibiting anomalous behavior in canonical profile order.",
    )
    rising_parameters: list[ParameterType] = Field(
        default_factory=list,
        description="Parameters exhibiting a RISING temporal trend in canonical profile order.",
    )
    primary_rationale: str = Field(
        ...,
        min_length=1,
        description="Descriptive, explainable rationale summarizing evidence without predictive claims.",
    )
    computed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when this assessment was evaluated.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )
