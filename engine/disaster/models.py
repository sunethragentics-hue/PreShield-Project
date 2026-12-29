"""Data models for PRE-SHIELD Multi-Disaster Architecture.

Architectural Boundaries:
- Pure data models defining disaster classification and static parameter profiles.
- Frozen Pydantic models with extra="forbid".
- Zero database persistence, external network calls, or simulation dependencies.
- Zero prediction, risk scoring, probability calculation, or emergency decision logic.
"""

from enum import Enum
from pydantic import BaseModel, ConfigDict, Field

from backend.app.models.observation import ParameterType


class DisasterType(str, Enum):
    """Supported physical hazard disaster types for PRE-SHIELD prototype."""

    FLOOD = "FLOOD"
    LANDSLIDE = "LANDSLIDE"
    EARTHQUAKE = "EARTHQUAKE"


class DisasterProfile(BaseModel):
    """Static descriptive configuration profile for a specific disaster type.

    Defines the canonical sensor parameters monitored for this hazard type.
    Does NOT contain prediction logic, risk thresholds, or intelligence scoring.
    """

    disaster_type: DisasterType = Field(
        ...,
        description="Hazard disaster type identifier (FLOOD, LANDSLIDE, EARTHQUAKE).",
    )
    supported_parameters: list[ParameterType] = Field(
        ...,
        min_length=1,
        description="Ordered list of canonical physical parameters monitored for this disaster profile.",
    )
    description: str = Field(
        ...,
        min_length=1,
        description="Human-readable summary of the disaster monitoring profile.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )
