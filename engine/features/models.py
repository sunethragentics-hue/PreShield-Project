"""Data models for temporal feature extraction and trend analysis."""

from datetime import datetime, timezone
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field
from backend.app.models.observation import ParameterType


class TrendDirection(str, Enum):
    """Directional trend classification over a historical observation window.

    Architectural Boundary:
    This is strictly a DESCRIPTIVE STATISTICAL TREND, NOT a flood prediction,
    hazard risk index, or emergency escalation indicator.
    """

    RISING = "RISING"
    FALLING = "FALLING"
    STABLE = "STABLE"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


class TemporalFeature(BaseModel):
    """Descriptive temporal feature metrics extracted over a defined time window.

    Architectural Rules:
    - Pure in-memory analytical feature representation.
    - Zero simulator-specific fields or hazard state interpretations.
    - Built exclusively from observations meeting QualityStatus.VALID.
    """

    site_id: str = Field(..., min_length=1, description="Monitoring site code.")
    parameter: ParameterType = Field(..., description="Monitored hazard parameter.")
    window_start: datetime = Field(..., description="UTC start timestamp of the evaluated window.")
    window_end: datetime = Field(..., description="UTC end timestamp of the evaluated window.")
    sample_count: int = Field(..., ge=0, description="Count of valid observations in the window.")
    latest_value: float | None = Field(
        default=None,
        description="Measurement value of the latest valid observation.",
    )
    first_value: float | None = Field(
        default=None,
        description="Measurement value of the earliest valid observation.",
    )
    mean: float | None = Field(
        default=None,
        description="Arithmetic mean of valid observation values in the window.",
    )
    minimum: float | None = Field(
        default=None,
        description="Minimum valid observation value in the window.",
    )
    maximum: float | None = Field(
        default=None,
        description="Maximum valid observation value in the window.",
    )
    absolute_change: float | None = Field(
        default=None,
        description="Arithmetic difference between latest and earliest values (latest - first).",
    )
    rate_of_change: float | None = Field(
        default=None,
        description="Rate of change per minute ((latest - first) / elapsed_minutes), or None if elapsed time is 0.",
    )
    trend_direction: TrendDirection = Field(
        ...,
        description="Directional trend classification (RISING, FALLING, STABLE, INSUFFICIENT_DATA).",
    )
    anomaly_count: int = Field(
        default=0,
        ge=0,
        description="Count of valid observations evaluated as ANOMALOUS within the window.",
    )
    anomaly_ratio: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Ratio of anomalous valid observations to total valid observations (anomaly_count / sample_count).",
    )
    computed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when the temporal feature was calculated.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )
