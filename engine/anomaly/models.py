"""Data models for baseline deviation and statistical anomaly detection."""

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field
from backend.app.models.observation import ParameterType


class AnomalyStatus(str, Enum):
    """Classification of statistical deviation from an established historical baseline.

    Architectural Boundary:
    This is strictly a STATISTICAL DEVIATION classification, NOT a disaster, flood,
    or risk assessment. It measures mathematical departure from a baseline profile.
    """

    NORMAL = "NORMAL"
    ANOMALOUS = "ANOMALOUS"
    INSUFFICIENT_BASELINE = "INSUFFICIENT_BASELINE"
    INSUFFICIENT_QUALITY = "INSUFFICIENT_QUALITY"


class AnomalyAssessment(BaseModel):
    """Analytical assessment evaluating an observation against an established baseline profile.

    Architectural Rules:
    - Pure computational result; decoupled from persistence and hazard prediction.
    - Evaluates mathematical deviation (z-score) against a synthetic prototype threshold.
    - Zero simulator-specific fields or hazard interpretations.
    """

    observation_id: UUID = Field(..., description="Target Observation UUID identifier.")
    site_id: str = Field(..., min_length=1, description="Monitoring site code.")
    parameter: ParameterType = Field(..., description="Monitored hazard parameter.")
    status: AnomalyStatus = Field(..., description="Evaluated statistical anomaly status.")
    value: float = Field(..., description="Measurement value from the evaluated observation.")
    baseline_mean: float | None = Field(
        default=None,
        description="Historical baseline arithmetic mean used for comparison.",
    )
    baseline_standard_deviation: float | None = Field(
        default=None,
        description="Historical baseline standard deviation used for comparison.",
    )
    deviation: float | None = Field(
        default=None,
        description="Raw arithmetic deviation (observation.value - baseline.mean).",
    )
    z_score: float | None = Field(
        default=None,
        description="Standardized z-score (deviation / baseline.standard_deviation), or None for zero variance.",
    )
    evaluated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when the anomaly detection evaluation occurred.",
    )
    reasons: list[str] = Field(
        default_factory=list,
        description="List of analytical findings, threshold details, or exclusion reasons.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )
