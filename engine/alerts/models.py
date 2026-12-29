"""Data models for PRE-SHIELD alerts and notification orchestration.

Architectural Rules:
- Pure data models decoupled from database persistence and external notification providers.
- Frozen Pydantic models with extra="forbid".
- Uses StateLevel from engine.state.models and ParameterType from backend.app.models.observation.
- Synthetic prototype models for software testing and validation only.
"""

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4
from pydantic import BaseModel, ConfigDict, Field

from backend.app.models.observation import ParameterType
from engine.state.models import StateLevel


class AlertSeverity(str, Enum):
    """Synthetic prototype alert severity levels.

    Prototype Disclaimer:
    These are software prototype severity classifications. They do NOT represent
    real-world emergency classifications, official disaster warning levels,
    or evacuation priorities.
    """

    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class AlertStatus(str, Enum):
    """Lifecycle status of an alert event."""

    CREATED = "CREATED"
    DISPATCHED = "DISPATCHED"
    SUPPRESSED = "SUPPRESSED"
    FAILED = "FAILED"


class NotificationChannel(str, Enum):
    """Logical delivery channels for notifications.

    Prototype Note:
    These are logical channel abstractions for local routing and simulated delivery.
    Zero external providers (Twilio, SendGrid, AWS SNS, etc.) are integrated.
    """

    CONSOLE = "CONSOLE"
    EMAIL = "EMAIL"
    SMS = "SMS"


class AlertEvent(BaseModel):
    """Structured, immutable operational alert event.

    Prototype Disclaimer:
    This model represents a software prototype alert event synthesized from upstream
    analytical pipeline assessments. It does NOT constitute a real-world flood warning,
    emergency instruction, evacuation recommendation, or disaster-response order.
    """

    alert_id: UUID = Field(
        default_factory=uuid4,
        description="Unique identifier for this alert event.",
    )
    site_id: str = Field(
        ...,
        min_length=1,
        description="Monitoring site code.",
    )
    disaster_type: str = Field(
        default="FLOOD",
        description="Hazard disaster type (FLOOD, LANDSLIDE, EARTHQUAKE).",
    )
    timestamp: datetime = Field(
        ...,
        description="UTC timestamp of the evaluated analytical evidence snapshot.",
    )
    state: StateLevel = Field(
        ...,
        description="Hazard state level evaluated by the Phase 4C state machine.",
    )
    severity: AlertSeverity = Field(
        ...,
        description="Synthetic prototype severity level (INFO, WARNING, CRITICAL).",
    )
    status: AlertStatus = Field(
        default=AlertStatus.CREATED,
        description="Lifecycle status of this alert event.",
    )
    title: str = Field(
        ...,
        min_length=1,
        description="Deterministic alert title based on state.",
    )
    message: str = Field(
        ...,
        min_length=1,
        description="Descriptive message summarizing contributing analytical context.",
    )
    primary_rationale: str = Field(
        ...,
        min_length=1,
        description="Analytical rationale explaining the condition.",
    )
    evidence_coverage: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Fraction of canonical hazard parameters available in supporting evidence.",
    )
    anomaly_count: int = Field(
        ...,
        ge=0,
        description="Total anomalous valid observations across all available parameters.",
    )
    anomalous_parameters: list[ParameterType] = Field(
        default_factory=list,
        description="Parameters exhibiting anomalous behavior in supporting evidence.",
    )
    rising_parameters: list[ParameterType] = Field(
        default_factory=list,
        description="Parameters exhibiting a RISING temporal trend in supporting evidence.",
    )
    rai_score: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Supporting synthetic RAI score if available, or None.",
    )
    rai_confidence: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Supporting synthetic RAI confidence indicator if available, or None.",
    )
    awe_status: str | None = Field(
        default=None,
        description="Supporting synthetic AWE status if available, or None.",
    )
    awe_estimated_minutes: float | None = Field(
        default=None,
        ge=0.0,
        description="Supporting synthetic AWE estimated window in minutes, or None.",
    )
    explanation_id: UUID | None = Field(
        default=None,
        description="Linked DecisionExplanation UUID if available for traceability.",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when this alert event was generated.",
    )
    notification_channels: list[NotificationChannel] = Field(
        default_factory=list,
        description="List of notification channels selected for this alert.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )


class NotificationAttempt(BaseModel):
    """Record of a simulated or in-memory notification delivery attempt."""

    attempt_id: UUID = Field(
        default_factory=uuid4,
        description="Unique identifier for this notification delivery attempt.",
    )
    alert_id: UUID = Field(
        ...,
        description="Identifier of the alert event being notified.",
    )
    channel: NotificationChannel = Field(
        ...,
        description="Logical notification channel used for this attempt.",
    )
    status: AlertStatus = Field(
        ...,
        description="Outcome of the delivery attempt (DISPATCHED or FAILED).",
    )
    attempted_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when the attempt occurred.",
    )
    recipient: str | None = Field(
        default=None,
        description="Optional recipient address or identifier.",
    )
    error_message: str | None = Field(
        default=None,
        description="Error details if the delivery attempt failed.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )


class NotificationResult(BaseModel):
    """Aggregate result of notification orchestration for an alert event."""

    alert_id: UUID = Field(
        ...,
        description="Identifier of the alert event.",
    )
    attempts: list[NotificationAttempt] = Field(
        default_factory=list,
        description="List of individual delivery attempts made across selected channels.",
    )
    successful_channels: list[NotificationChannel] = Field(
        default_factory=list,
        description="List of channels where dispatch succeeded.",
    )
    failed_channels: list[NotificationChannel] = Field(
        default_factory=list,
        description="List of channels where dispatch failed.",
    )
    overall_status: AlertStatus = Field(
        ...,
        description="Overall status of the notification orchestration (DISPATCHED, FAILED, SUPPRESSED).",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )
