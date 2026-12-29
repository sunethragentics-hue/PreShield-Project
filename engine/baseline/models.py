"""Data models for historical baseline profiles and statistical representations."""

from datetime import datetime, timezone
from uuid import UUID, uuid4
from pydantic import BaseModel, ConfigDict, Field
from backend.app.models.observation import ParameterType


class InsufficientDataError(ValueError):
    """Raised when a baseline profile cannot be constructed due to zero or inadequate valid samples."""

    pass


class BaselineProfile(BaseModel):
    """Descriptive statistical baseline profile calculated from historical valid observations.

    Architectural Rules:
    - Descriptive measurement of past data; NOT a hazard prediction or risk index.
    - Built exclusively from observations evaluated as QualityStatus.VALID.
    - Population standard deviation is strictly applied for baseline profiles.
    """

    profile_id: UUID = Field(
        default_factory=uuid4,
        description="Unique identifier for this baseline profile.",
    )
    site_id: str = Field(..., description="Monitoring site code.")
    disaster_type: str = Field(default="FLOOD", description="Disaster type for this baseline (FLOOD, LANDSLIDE, EARTHQUAKE).")
    parameter: ParameterType = Field(..., description="Monitored hazard parameter.")
    sample_count: int = Field(..., ge=1, description="Number of valid samples in the baseline window.")
    mean: float = Field(..., description="Arithmetic mean (sum(x) / N).")
    standard_deviation: float = Field(
        ...,
        ge=0.0,
        description="Population standard deviation (sqrt(sum((x - mean)^2) / N)).",
    )
    minimum: float = Field(..., description="Minimum observed valid value in the sample.")
    maximum: float = Field(..., description="Maximum observed valid value in the sample.")
    start_time: datetime = Field(..., description="UTC timestamp of the earliest valid observation in the baseline.")
    end_time: datetime = Field(..., description="UTC timestamp of the latest valid observation in the baseline.")
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC creation timestamp of the baseline profile.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )
