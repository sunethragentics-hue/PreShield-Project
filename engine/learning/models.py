"""Data models for controlled continuous learning and adaptive baseline versioning.

Architectural Rules:
- Pure analytical models decoupled from database persistence and emergency systems.
- Frozen Pydantic models with extra="forbid".
- Strict lineage tracking and auditability for baseline evolution.
- Population standard deviation is strictly enforced for baseline statistics.
"""

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4
from pydantic import BaseModel, ConfigDict, Field

from backend.app.models.observation import ParameterType


class LearningEligibility(str, Enum):
    """Eligibility classification for incoming observations in baseline learning.

    Rules:
    - ELIGIBLE: Observation is VALID, NORMAL, matching expected site/parameter, and in chronological order.
    - REJECTED_QUALITY: Observation is INVALID or DEGRADED.
    - REJECTED_ANOMALY: Observation is ANOMALOUS or cannot establish normality.
    - REJECTED_PARAMETER: Parameter does not match the target baseline parameter.
    - REJECTED_SITE: Site does not match the target baseline site.
    - REJECTED_TIMESTAMP: Observation timestamp regresses or duplicates a previously learned point.
    - REJECTED_BASELINE: Baseline context is missing or invalid.
    """

    ELIGIBLE = "ELIGIBLE"
    REJECTED_QUALITY = "REJECTED_QUALITY"
    REJECTED_ANOMALY = "REJECTED_ANOMALY"
    REJECTED_PARAMETER = "REJECTED_PARAMETER"
    REJECTED_SITE = "REJECTED_SITE"
    REJECTED_TIMESTAMP = "REJECTED_TIMESTAMP"
    REJECTED_BASELINE = "REJECTED_BASELINE"


class LearningDecision(BaseModel):
    """Deterministic eligibility decision for a single candidate observation."""

    observation_id: UUID = Field(
        ...,
        description="Target Observation UUID identifier.",
    )
    site_id: str = Field(
        ...,
        min_length=1,
        description="Monitoring site code.",
    )
    disaster_type: str = Field(
        default="FLOOD",
        description="Disaster type for learning evaluation (FLOOD, LANDSLIDE, EARTHQUAKE).",
    )
    parameter: ParameterType = Field(
        ...,
        description="Hazard parameter type.",
    )
    decision: LearningEligibility = Field(
        ...,
        description="Eligibility decision result.",
    )
    reason: str = Field(
        ...,
        min_length=1,
        description="Descriptive reason explaining the eligibility decision.",
    )
    evaluated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when the eligibility was evaluated.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )


class BaselineStatistics(BaseModel):
    """Descriptive aggregate statistics representing a baseline distribution.

    Mathematical Boundary:
    Uses population standard deviation: sqrt(sum((x - mean)^2) / N).
    """

    sample_count: int = Field(
        ...,
        ge=0,
        description="Number of observations represented in the statistical aggregate.",
    )
    mean: float = Field(
        ...,
        description="Arithmetic mean value.",
    )
    standard_deviation: float = Field(
        ...,
        ge=0.0,
        description="Population standard deviation.",
    )
    minimum: float = Field(
        ...,
        description="Minimum value in the distribution.",
    )
    maximum: float = Field(
        ...,
        description="Maximum value in the distribution.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )


class BaselineUpdateProposal(BaseModel):
    """Proposed baseline modification resulting from a batch of eligible observations.

    Auditability:
    Proposals must be explicitly reviewed and approved by BaselineApprovalPolicy
    before becoming an active BaselineVersion.
    """

    proposal_id: UUID = Field(
        default_factory=uuid4,
        description="Unique identifier for this baseline update proposal.",
    )
    site_id: str = Field(
        ...,
        min_length=1,
        description="Monitoring site code.",
    )
    disaster_type: str = Field(
        default="FLOOD",
        description="Disaster type for this proposal (FLOOD, LANDSLIDE, EARTHQUAKE).",
    )
    parameter: ParameterType = Field(
        ...,
        description="Hazard parameter type.",
    )
    previous_sample_count: int = Field(
        ...,
        ge=0,
        description="Sample count prior to this update proposal.",
    )
    added_sample_count: int = Field(
        ...,
        ge=0,
        description="Count of new eligible observation samples included in this proposal.",
    )
    proposed_sample_count: int = Field(
        ...,
        ge=0,
        description="Total sample count if this proposal is accepted (previous + added).",
    )
    previous_statistics: BaselineStatistics = Field(
        ...,
        description="Statistics of the baseline prior to update.",
    )
    proposed_statistics: BaselineStatistics = Field(
        ...,
        description="Proposed updated statistics combining previous and eligible new observations.",
    )
    source_observation_ids: list[UUID] = Field(
        default_factory=list,
        description="Explicit list of contributing canonical observation UUIDs.",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when this proposal was formulated.",
    )
    status: str = Field(
        default="PROPOSED",
        description="Proposal lifecycle state: PROPOSED, APPROVED, or REJECTED.",
    )
    rejection_reasons: list[str] = Field(
        default_factory=list,
        description="List of reasons if the proposal was rejected during validation.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )


class BaselineVersion(BaseModel):
    """Auditable, versioned historical baseline record with explicit provenance lineage."""

    version_id: UUID = Field(
        default_factory=uuid4,
        description="Globally unique identifier for this baseline version.",
    )
    site_id: str = Field(
        ...,
        min_length=1,
        description="Monitoring site code.",
    )
    parameter: ParameterType = Field(
        ...,
        description="Hazard parameter type.",
    )
    version_number: int = Field(
        ...,
        ge=1,
        description="Monotonically increasing version number for this (site_id, parameter).",
    )
    statistics: BaselineStatistics = Field(
        ...,
        description="Aggregate baseline statistics for this version.",
    )
    source_observation_ids: list[UUID] = Field(
        default_factory=list,
        description="Explicit list of contributing canonical observation UUIDs in this version.",
    )
    parent_version_id: UUID | None = Field(
        default=None,
        description="Identifier of the immediate parent version, or None for initial version (v1).",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when this version was established.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )
