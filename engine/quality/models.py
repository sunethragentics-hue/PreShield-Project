"""Data models and classifications for observation data quality evaluation."""

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class QualityStatus(str, Enum):
    """Data quality classification for analytical telemetry ingestion.

    Architectural Boundary:
    This is strictly a DATA QUALITY classification, NOT a hazard or risk classification.
    Values indicate technical integrity, sensor health, and structural compliance.
    """

    VALID = "VALID"
    DEGRADED = "DEGRADED"
    INVALID = "INVALID"


class QualityAssessment(BaseModel):
    """Analytical assessment of an observation's data hygiene and technical validity.

    Produced independently from the canonical Observation schema to preserve source agnosticism.
    """

    observation_id: UUID = Field(..., description="Target Observation UUID.")
    status: QualityStatus = Field(..., description="Evaluated data quality status.")
    reasons: list[str] = Field(
        default_factory=list,
        description="List of rule violations or quality notes explaining the status.",
    )
    evaluated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when the evaluation was executed.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )
