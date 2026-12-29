"""Data models for Risk/Action Intelligence (RAI) and Action Window Estimation (AWE).

Architectural Boundaries:
- Pure analytical models decoupled from database persistence, alerts, and emergency dispatch.
- Frozen Pydantic models with extra="forbid".
- Uses StateLevel from engine.state.models; does NOT duplicate state machine enums.
- Synthetic prototype models for software testing and validation only.
"""

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4
from pydantic import BaseModel, ConfigDict, Field

from engine.state.models import StateLevel

# Re-export / alias StateCode for compatibility
StateCode = StateLevel


class AWEStatus(str, Enum):
    """Execution status for synthetic Action Window Estimation (AWE)."""

    ESTIMATED = "ESTIMATED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class RAIAssessment(BaseModel):
    """Deterministic synthetic Risk/Action Intelligence (RAI) score assessment.

    Prototype Disclaimer:
    This score is a synthetic prototype value for software validation. It is NOT
    a real-world flood risk score, disaster probability, or emergency threshold.
    """

    assessment_id: UUID = Field(
        default_factory=uuid4,
        description="Unique identifier for this RAI assessment.",
    )
    site_id: str = Field(
        ...,
        min_length=1,
        description="Monitoring site code.",
    )
    state: StateLevel = Field(
        ...,
        description="Hazard state level evaluated by the Phase 4C state machine.",
    )
    evidence_coverage: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Fraction of canonical parameters available in the supporting evidence snapshot.",
    )
    anomaly_ratio: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Aggregate anomaly ratio across available telemetry parameter features.",
    )
    rising_parameter_count: int = Field(
        ...,
        ge=0,
        le=3,
        description="Count of available parameter features exhibiting a RISING trend direction.",
    )
    anomalous_parameter_count: int = Field(
        ...,
        ge=0,
        le=3,
        description="Count of parameters with at least one anomalous observation in the evidence snapshot.",
    )
    rai_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Deterministic synthetic RAI score clamped to [0.0, 1.0].",
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Synthetic prototype confidence indicator clamped to [0.0, 1.0].",
    )
    computed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when the RAI assessment was calculated.",
    )
    reasons: list[str] = Field(
        default_factory=list,
        description="Descriptive analytical rationale explaining components contributing to the score.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )


class AWEAssessment(BaseModel):
    """Deterministic synthetic Action Window Estimation (AWE) assessment.

    Prototype Disclaimer:
    This window is a synthetic prototype duration for software state testing. It is NOT
    an evacuation time, flood prediction window, or real-world emergency action time.
    """

    assessment_id: UUID = Field(
        default_factory=uuid4,
        description="Unique identifier for this AWE assessment.",
    )
    site_id: str = Field(
        ...,
        min_length=1,
        description="Monitoring site code.",
    )
    state: StateLevel = Field(
        ...,
        description="Hazard state level evaluated by the Phase 4C state machine.",
    )
    rai_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Supporting synthetic RAI score used in window estimation.",
    )
    estimated_window_minutes: float | None = Field(
        default=None,
        description="Estimated synthetic prototype action window in minutes, or None if not applicable.",
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Synthetic prototype confidence indicator clamped to [0.0, 1.0].",
    )
    status: AWEStatus = Field(
        ...,
        description="AWE evaluation status (ESTIMATED, INSUFFICIENT_EVIDENCE, NOT_APPLICABLE).",
    )
    computed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when the AWE assessment was calculated.",
    )
    reasons: list[str] = Field(
        default_factory=list,
        description="Descriptive analytical rationale explaining the window estimation.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )
